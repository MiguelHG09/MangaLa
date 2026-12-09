import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from ..auth import get_current_user, get_optional_user
from ..database import get_session
from ..models import (
    Category,
    Chapter,
    ChapterPage,
    ChapterPoll,
    ChapterPollVote,
    ChapterUnlock,
    CreatorEarning,
    EditorialModerationLog,
    GlossaryTerm,
    MangalaProfile,
    MerchItem,
    OfflineEncryptedDownload,
    PageComment,
    PanelClip,
    PresaleCampaign,
    ReadingTelemetry,
    SmartSplitContract,
    Tag,
    TournamentEdition,
    TournamentEnrollment,
    TokenLedger,
    TournamentVote,
    User,
    Work,
    WorkTag,
)
from ..media import delete_uploaded, read_upload, save_image
from ..validation import audit, bad, check_rate, choice, clean_text, int_range, optional_text, page_params
from ..visibility import (
    NOVEL_MIN_WORDS,
    chapter_publication,
    is_age_blocked,
    is_author_or_admin,
    is_chapter_free,
    is_chapter_released,
    is_work_visible,
    novel_word_count,
    public_profile,
    rating_summary,
    reading_minutes,
    released_chapters_clause,
)

router = APIRouter(
    prefix="/api/works",
    tags=["3. Catálogo 3FN, Creación de Obra, #Tags y Subida WebP sin PDF (W4, W5A, W7, M2, M4, M7)"],
)

# W5A / W5B (HU-14/15/16): límites de la subida de capítulos. Cada página pasa por media.py (15 MB, solo
# JPG/PNG/WebP, sin PDF, sin metadatos) y se guarda como WebP; las de webtoon se limitan por ancho.
MAX_CHAPTER_PAGES = 60
MAX_CHAPTER_TITLE = 120
MAX_NOVEL_CHARS = 200_000
MAX_CHAPTER_TOKEN_COST = 500
# HU-03.2 DoD-4: publicar ya, programar el estreno o guardar como borrador; mini-encuesta opcional.
PUBLISH_MODES = ("NOW", "SCHEDULED", "DRAFT")
SCHEDULE_MIN = timedelta(minutes=5)
SCHEDULE_MAX = timedelta(days=90)
POLL_QUESTION_MIN, POLL_QUESTION_MAX = 5, 140
POLL_OPTION_MAX = 80
POLL_OPTIONS_MIN, POLL_OPTIONS_MAX = 2, 4

# M5A (HU-20): comentarios por página.
MAX_COMMENT_CHARS = 500
MAX_NOVEL_ANCHOR = 500  # en novela ligera el comentario se ancla a una pantalla o párrafo (1..500)
COMMENTS_PER_WINDOW = 20
COMMENT_WINDOW = timedelta(minutes=10)


def exigir_autoria(work: Work, user: User, session: Session) -> None:
    """Solo el autor de la obra (su perfil Mangala) o un SUPERADMIN pueden modificarla."""
    if not is_author_or_admin(work, user, session):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el autor de esta obra puede modificarla.",
        )


def _es_dupla(work: Work, user: Optional[User], session: Session) -> bool:
    """True si el usuario es SUPERADMIN, el autor o el co-autor (Smart Split) de la obra."""
    if is_author_or_admin(work, user, session):
        return True
    if user is None:
        return False
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    contract = session.exec(select(SmartSplitContract).where(SmartSplitContract.work_id == work.id)).first()
    return bool(profile and contract and profile.id == contract.collaborator_author_id)


def _scheduled_at(raw: str, now: datetime) -> datetime:
    """Fecha de estreno: ISO 8601 (con zona horaria o en UTC), entre 5 minutos y 90 días desde ahora."""
    try:
        when = datetime.fromisoformat((raw or "").strip().replace("Z", "+00:00"))
    except ValueError:
        bad("Elige la fecha y hora del estreno.")
    if when.tzinfo is not None:
        when = when.astimezone(timezone.utc).replace(tzinfo=None)
    if when < now + SCHEDULE_MIN:
        bad("El estreno debe programarse al menos 5 minutos en el futuro.")
    if when > now + SCHEDULE_MAX:
        bad("El estreno se puede programar hasta 90 días adelante.")
    return when


def _poll_fields(question: str, options_raw: str) -> Optional[tuple]:
    """(pregunta, opciones) de la mini-encuesta, o None si el autor no la usa. Opciones: lista JSON o una por línea."""
    question = (question or "").strip()
    raw = (options_raw or "").strip()
    if not question and not raw:
        return None
    question = clean_text(question, "La pregunta de la encuesta", POLL_QUESTION_MAX)
    if len(question) < POLL_QUESTION_MIN:
        bad(f"La pregunta de la encuesta necesita al menos {POLL_QUESTION_MIN} caracteres.")
    try:
        parsed = json.loads(raw) if raw.startswith("[") else raw.splitlines()
    except ValueError:
        bad("Las opciones de la encuesta no son válidas.")
    if not isinstance(parsed, list):
        bad("Las opciones de la encuesta no son válidas.")
    options = [clean_text(str(o), "Cada opción", POLL_OPTION_MAX) for o in parsed if str(o).strip()]
    if not POLL_OPTIONS_MIN <= len(options) <= POLL_OPTIONS_MAX:
        bad(f"La encuesta necesita entre {POLL_OPTIONS_MIN} y {POLL_OPTIONS_MAX} opciones.")
    if len({o.lower() for o in options}) != len(options):
        bad("Las opciones de la encuesta no se pueden repetir.")
    return question, options


def _poll_view(session: Session, chapter: Chapter, user: Optional[User], can_manage: bool) -> Optional[dict]:
    """Mini-encuesta del capítulo. Los resultados se ven después de responder (el autor siempre los ve)."""
    poll = session.exec(select(ChapterPoll).where(ChapterPoll.chapter_id == chapter.id)).first()
    if not poll:
        return None
    votes = session.exec(select(ChapterPollVote).where(ChapterPollVote.poll_id == poll.id)).all()
    mine = next((v.option_index for v in votes if user and v.user_id == user.id), None)
    show = can_manage or mine is not None
    counts = [0] * len(poll.options)
    for v in votes:
        if 0 <= v.option_index < len(counts):
            counts[v.option_index] += 1
    return {
        "id": poll.id,
        "question": poll.question,
        "options": poll.options,
        "my_vote": mine,
        "total_votes": len(votes) if show else None,
        "counts": counts if show else None,
    }


def _chapter_summary(session: Session, chapter: Chapter, can_manage: bool, now: datetime) -> dict:
    """Capítulo para listas (catálogo, Studio): sin el texto de la novela."""
    summary = {
        "id": chapter.id,
        "chapter_number": chapter.chapter_number,
        "title": chapter.title,
        "requires_tokens": chapter.requires_tokens,
        "token_cost": chapter.token_cost,
        "published_at": chapter.published_at,
    }
    if can_manage:
        words = novel_word_count(chapter.novel_content_md)
        poll = session.exec(select(ChapterPoll.id).where(ChapterPoll.chapter_id == chapter.id)).first()
        summary.update({
            "publication": chapter_publication(chapter, now),
            "word_count": words,
            "has_poll": poll is not None,
        })
    return summary


# W4 (HU-12 / HU-13): reglas de la ficha de obra.
WORK_FORMATS = ("MANGA_COMIC", "WEBTOON_VERTICAL", "NOVELA_LIGERA", "ONE_SHOT")
WORK_AGE_RATINGS = ("ATP", "PLUS_13", "PLUS_16")
WORK_TITLE_MIN, WORK_TITLE_MAX = 3, 120
WORK_SYNOPSIS_MIN, WORK_SYNOPSIS_MAX = 20, 1000
WORK_MAX_TAGS = 10
TAG_RE = re.compile(r"^#[^\W_]{2,30}$")


class CreateWorkRequest(BaseModel):
    title: str
    format: str = "MANGA_COMIC"  # MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    reading_dir: str = "RTL"  # RTL | LTR
    age_rating: str = "PLUS_16"  # ATP | PLUS_13 | PLUS_16
    category_slug: str = "fantasia-mesoamericana"
    tags: List[str] = ["#MitologíaMaya", "#Nahual", "#Acción"]
    synopsis: str
    submit_to_review: bool = True


# W7 (HU-26): repartos permitidos del Smart Split (autor principal / co-autor).
SPLITS_PERMITIDOS = ((50, 50), (60, 40))
MAX_HIATUS_NOTE = 80


class CollabSettingsRequest(BaseModel):
    # Sin pseudónimo (None o "") no se toca el contrato: solo se guarda la pausa.
    partner_pen_name: Optional[str] = None
    primary_share_pct: int = 50
    collaborator_share_pct: int = 50
    hiatus_active: bool = False
    hiatus_return_note: Optional[str] = None
    # True termina el contrato de dupla vigente (las ganancias ya repartidas no cambian).
    end_contract: bool = False


# W7 (HU-26): glosario oficial sin spoilers.
MAX_GLOSSARY_TERMS = 200
MAX_GLOSSARY_TERM = 80
MAX_GLOSSARY_DEFINITION = 600


class GlossaryTermRequest(BaseModel):
    term: str
    definition: str
    min_chapter_number: int = 1


@router.get("")
def list_works_normalized(
    format: Optional[str] = None,
    tag: Optional[str] = None,
    moderation_status: Optional[str] = "PUBLISHED",
    hidden_gems_only: bool = False,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M2 / M3 / M4 / M7 / W1: Lista obras uniendo sus tablas normalizadas (3FN). Por defecto solo PUBLISHED.
    - Obras no publicadas (borradores, en revisión): solo las ve su autor o un SUPERADMIN.
    - Candado +16: las obras PLUS_16 no aparecen para cuentas menores de 16 años.
    - El autor se devuelve con su perfil público (sin teléfono, banco ni saldos).
    """
    works = session.exec(select(Work)).all()
    now = datetime.utcnow()
    result = []
    for w in works:
        if moderation_status and moderation_status != "ALL" and w.moderation_status != moderation_status:
            continue
        if not is_work_visible(w, current_user, session) or is_age_blocked(w, current_user):
            continue
        if format and w.format != format:
            continue
        if hidden_gems_only and w.verified_readers_count >= 300:
            continue

        category = session.get(Category, w.category_id)
        work_tag_links = session.exec(
            select(WorkTag).where(WorkTag.work_id == w.id)
        ).all()
        tags = [session.get(Tag, link.tag_id) for link in work_tag_links]
        tag_slugs = [t.slug for t in tags if t]

        if tag and not any(tag.lower() in s.lower() for s in tag_slugs):
            continue

        author = session.get(MangalaProfile, w.author_profile_id)
        manages = _es_dupla(w, current_user, session)
        chapter_query = select(Chapter).where(Chapter.work_id == w.id).order_by(Chapter.chapter_number)
        if not manages:  # los lectores no ven borradores ni capítulos programados
            chapter_query = chapter_query.where(released_chapters_clause(now))
        chapters = [_chapter_summary(session, c, manages, now) for c in session.exec(chapter_query).all()]
        presale = session.exec(
            select(PresaleCampaign).where(PresaleCampaign.work_id == w.id)
        ).first()
        merch = session.exec(
            select(MerchItem).where(MerchItem.work_id == w.id)
        ).all()
        # Glosario sin spoilers: el catálogo solo trae los términos del capítulo 1; el autor, su dupla
        # y el SuperAdmin ven todos (los necesitan en W7). La ficha M4 filtra según el avance del lector.
        glossary_query = select(GlossaryTerm).where(GlossaryTerm.work_id == w.id)
        if not manages:
            glossary_query = glossary_query.where(GlossaryTerm.min_chapter_number <= 1)
        glossary = session.exec(glossary_query.order_by(GlossaryTerm.min_chapter_number, GlossaryTerm.id)).all()
        smart_split = session.exec(
            select(SmartSplitContract).where(SmartSplitContract.work_id == w.id)
        ).first()
        enrollments = session.exec(
            select(TournamentEnrollment).where(TournamentEnrollment.work_id == w.id)
        ).all()

        result.append(
            {
                "work": w,
                "category": category,
                "tags": tag_slugs,
                "author": public_profile(author),
                "chapters": chapters,
                "presale_campaign": presale,
                "merch_items": merch,
                "glossary_terms": glossary,
                "smart_split_contract": smart_split,
                "tournament_enrollments": enrollments,
            }
        )
    return result


@router.post("")
def create_work_normalized(
    payload: CreateWorkRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W4 (HU-12 / HU-13): crea una obra en 3FN (IN_REVIEW para moderación en SA2, o DRAFT) con sus #Tags.
    Valida título (3–120), sinopsis (20–1000), formato, clasificación (sin +18), categoría activa y de 1 a 10
    #Tags. Un #Tag nuevo se crea en el catálogo; uno desactivado por el SuperAdmin en SA2 no se puede usar.
    """
    if (payload.age_rating or "").strip().upper() in ("PLUS_18", "+18", "NSFW"):
        bad("Contenido +18 / NSFW está prohibido en MangaLa.")

    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    if not profile:
        bad("Primero debes activar tu perfil Mangala en el Web Studio.")

    title = clean_text(payload.title, "El título de la obra", WORK_TITLE_MAX, WORK_TITLE_MIN)
    synopsis = clean_text(payload.synopsis, "La sinopsis", WORK_SYNOPSIS_MAX, WORK_SYNOPSIS_MIN)
    work_format = choice(payload.format, WORK_FORMATS, "Formato")
    age_rating = choice(payload.age_rating, WORK_AGE_RATINGS, "Clasificación de edad")
    reading_dir = choice(payload.reading_dir, ("RTL", "LTR"), "Sentido de lectura")

    category = session.exec(
        select(Category).where(Category.slug == (payload.category_slug or "").strip())
    ).first()
    if not category or not category.is_active:
        bad("Elige una categoría oficial activa.")

    tag_slugs: List[str] = []
    for raw_tag in payload.tags or []:
        slug = "#" + (raw_tag or "").strip().lstrip("#")
        if not TAG_RE.match(slug):
            bad(f"#Tag no válido: «{raw_tag}». Usa de 2 a 30 letras o números, sin espacios.")
        if slug.lower() not in (s.lower() for s in tag_slugs):
            tag_slugs.append(slug)
    if not tag_slugs:
        bad("Elige al menos un #Tag para que los lectores encuentren tu obra.")
    if len(tag_slugs) > WORK_MAX_TAGS:
        bad(f"Máximo {WORK_MAX_TAGS} #Tags por obra.")

    tag_objs = []
    for slug in tag_slugs:
        tag_obj = session.exec(select(Tag).where(func.lower(Tag.slug) == slug.lower())).first()
        if tag_obj and not tag_obj.is_active:
            bad(f"El #Tag {tag_obj.slug} fue desactivado por el equipo editorial. Elige otro.")
        if not tag_obj:
            tag_obj = Tag(slug=slug, display_name=slug.lstrip("#"), tag_type="THEME")
            session.add(tag_obj)
            session.flush()
        tag_objs.append(tag_obj)

    # Slug único aunque el autor repita el título (antes chocaba con la regla UNIQUE y respondía 500).
    base_slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "obra"
    slug = f"{base_slug}-{profile.id}"
    suffix = 2
    while session.exec(select(Work.id).where(Work.slug == slug)).first():
        slug = f"{base_slug}-{profile.id}-{suffix}"
        suffix += 1

    work = Work(
        author_profile_id=profile.id,
        category_id=category.id,
        title=title,
        slug=slug,
        format=work_format,
        reading_dir=reading_dir if work_format == "MANGA_COMIC" else "LTR",
        age_rating=age_rating,
        synopsis=synopsis,
        moderation_status="IN_REVIEW" if payload.submit_to_review else "DRAFT",
        verified_votes_count=0,
        verified_readers_count=1,
        is_tournament_winner=False,
        boost_48h_active=True,
    )
    session.add(work)
    session.flush()
    for tag_obj in tag_objs:
        session.add(WorkTag(work_id=work.id, tag_id=tag_obj.id))
    audit(session, current_user.id, "WORK_CREATED",
          f"Obra '{title}' (id {work.id}) creada como {work.moderation_status}.")
    session.commit()
    session.refresh(work)

    return {"status": "created", "work": work, "tags": [t.slug for t in tag_objs]}


@router.post("/{work_id}/cover")
async def upload_work_cover(
    work_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W4 (HU-12 / HU-13): sube o cambia la portada de la obra. Pasa por media.py (8 MB, JPG/PNG/WebP, sin PDF,
    sin metadatos, máximo 1200 px) y se guarda como WebP. La portada anterior subida por aquí se borra.
    """
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)
    saved = save_image(await read_upload(file, "cover"), "cover")
    previous = work.cover_url
    work.cover_url = saved.url
    session.add(work)
    audit(session, current_user.id, "WORK_COVER_UPDATED", f"Portada nueva de la obra '{work.title}' (id {work.id}).")
    session.commit()
    if previous != saved.url:
        delete_uploaded(previous)
    return {"status": "updated", "cover_url": saved.url, "width": saved.width, "height": saved.height}


@router.post("/{work_id}/illustrations")
async def upload_novel_illustration(
    work_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W5B (HU-16): ilustración para el texto de una novela ligera. Devuelve la URL y el Markdown listo para
    pegar en novel_content_md (el lector M5B lo muestra dentro del capítulo).
    """
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)
    saved = save_image(await read_upload(file, "page"), "page")
    return {"url": saved.url, "width": saved.width, "height": saved.height, "markdown": f"![Ilustración]({saved.url})"}


@router.post("/{work_id}/chapters")
async def upload_chapter_normalized(
    work_id: int,
    chapter_number: int = Form(...),
    title: str = Form(...),
    requires_tokens: bool = Form(True),
    token_cost: int = Form(15),
    novel_content_md: str = Form(""),
    publish_mode: str = Form("NOW"),
    scheduled_at: str = Form(""),
    poll_question: str = Form(""),
    poll_options: str = Form(""),
    files: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W5A / W5B (HU-14/15/16 · HU-03.2/03.3 de la matriz): publica, programa o guarda como borrador un capítulo.
    - publish_mode: NOW (los lectores lo ven ya), SCHEDULED (scheduled_at: estreno entre 5 min y 90 días) o DRAFT.
    - poll_question + poll_options (2 a 4, lista JSON o una por línea): mini-encuesta al final del capítulo.
    - Cada página se guarda también en 360, 720 y 1080 px de ancho para que la App baje la que necesita. Manga y webtoon: de 1 a 60 páginas JPG/PNG/WebP (PDF rechazado),
    cada una por media.py (15 MB, sin metadatos) y guardada como WebP en chapter_pages (3FN); las páginas de
    webtoon se limitan por ancho (1600 px) para no achicar la tira. Novela ligera: texto Markdown obligatorio.
    El sello SHA-256 de autoría cubre los datos del capítulo y los bytes originales de cada página.
    """
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)

    chapter_number = int_range(chapter_number, "El número de capítulo", 1, 10_000)
    title = clean_text(title, "El título del capítulo", MAX_CHAPTER_TITLE)
    novel_content_md = optional_text(novel_content_md, "El texto del capítulo", MAX_NOVEL_CHARS)
    token_cost = int_range(token_cost, "El costo en Plumas", 1, MAX_CHAPTER_TOKEN_COST) if requires_tokens else 0
    is_novel = work.format == "NOVELA_LIGERA"
    now = datetime.utcnow()
    mode = choice(publish_mode, PUBLISH_MODES, "El modo de publicación")
    release_at = _scheduled_at(scheduled_at, now) if mode == "SCHEDULED" else now
    poll = _poll_fields(poll_question, poll_options)
    files = [f for f in files if f is not None]
    if is_novel and not novel_content_md.strip():
        bad("Escribe el texto del capítulo.")
    if not is_novel and not files:
        bad("Agrega al menos una página.")
    if len(files) > MAX_CHAPTER_PAGES:
        bad(f"Un capítulo puede tener máximo {MAX_CHAPTER_PAGES} páginas.")
    if session.exec(select(Chapter.id).where(Chapter.work_id == work.id, Chapter.chapter_number == chapter_number)).first():
        bad(f"El capítulo {chapter_number} ya existe en esta obra.", status.HTTP_409_CONFLICT)

    hasher = hashlib.sha256()
    hasher.update(f"{work_id}:{chapter_number}:{title}:{novel_content_md}".encode("utf-8"))
    kind = "strip" if work.format == "WEBTOON_VERTICAL" else "page"
    saved_pages = []
    try:
        for upload in files:
            filename = (upload.filename or "").lower()
            if filename.endswith(".pdf") or upload.content_type == "application/pdf":
                bad("Archivo PDF rechazado: MangaLa prohíbe subir PDFs. Sube imágenes JPG/PNG/WebP por página.")
            raw = await read_upload(upload, kind)
            hasher.update(raw)
            saved_pages.append(save_image(raw, kind))

        chapter = Chapter(
            work_id=work_id,
            chapter_number=chapter_number,
            title=title,
            requires_tokens=requires_tokens,
            token_cost=token_cost,
            novel_content_md=novel_content_md,
            sha256_authorship_seal=hasher.hexdigest(),
            moderation_status="DRAFT" if mode == "DRAFT" else "PUBLISHED",
            published_at=release_at,
        )
        session.add(chapter)
        session.flush()
        if poll:
            session.add(ChapterPoll(chapter_id=chapter.id, question=poll[0], options=poll[1]))
        for page_num, saved in enumerate(saved_pages, start=1):
            session.add(
                ChapterPage(
                    chapter_id=chapter.id,
                    page_number=page_num,
                    image_webp_url=saved.url,
                    width_px=saved.width,
                    height_px=saved.height,
                    file_size_kb=max(1, saved.size_bytes // 1024),
                    has_double_spread_warning=(saved.width > saved.height),
                    retention_pct=100,
                    image_variants=saved.variants,
                )
            )
        session.commit()
    except IntegrityError:
        session.rollback()
        for saved in saved_pages:
            delete_uploaded(saved.url)
        bad(f"El capítulo {chapter_number} ya existe en esta obra.", status.HTTP_409_CONFLICT)
    except BaseException:
        # Una página inválida (o cualquier error) no deja archivos sueltos de las páginas ya procesadas.
        session.rollback()
        for saved in saved_pages:
            delete_uploaded(saved.url)
        raise
    session.refresh(chapter)
    words = novel_word_count(chapter.novel_content_md) if is_novel else None

    return {
        "status": {"NOW": "published", "SCHEDULED": "scheduled", "DRAFT": "draft"}[mode],
        "publication": chapter_publication(chapter),
        "published_at": chapter.published_at,
        "sha256_authorship_seal": chapter.sha256_authorship_seal,
        "webp_pages_count": len(saved_pages),
        "page_sizes": [360, 720, 1080] if saved_pages else [],
        "word_count": words,
        "reading_minutes": reading_minutes(words) if words else None,
        "counts_for_tournament": (words >= NOVEL_MIN_WORDS) if is_novel else True,
        "has_poll": poll is not None,
        "chapter": _chapter_summary(session, chapter, True, datetime.utcnow()),
    }


@router.put("/{work_id}/collab")
def update_collab_and_hiatus(
    work_id: int,
    payload: CollabSettingsRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W7 (HU-26): Modo Pausa Ética (Hiatus) y contrato Smart Split de la obra.
    - Pausa: al activarla hay que anunciar la fecha de regreso (máx. 80 caracteres).
    - Dupla: con `partner_pen_name` crea el contrato si no existe o lo actualiza. Solo 50/50 o 60/40 (suma 100),
      el co-autor debe ser otro Mangala registrado. `end_contract: true` termina el contrato vigente.
      Las ganancias ya registradas no cambian (creator_earnings es solo de inserción).
    """
    if payload.primary_share_pct + payload.collaborator_share_pct != 100:
        bad("La suma del Smart Split debe ser exactamente 100%.")
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)

    note = optional_text(payload.hiatus_return_note, "La fecha de regreso", MAX_HIATUS_NOTE)
    if payload.hiatus_active and not note:
        bad("Indica la fecha de regreso que verán tus lectores.")
    work.hiatus_active = payload.hiatus_active
    work.hiatus_return_note = note or None
    session.add(work)

    contract = session.exec(
        select(SmartSplitContract).where(SmartSplitContract.work_id == work_id)
    ).first()
    partner_name = (payload.partner_pen_name or "").strip()
    if payload.end_contract:
        if contract:
            audit(session, current_user.id, "SMART_SPLIT_ENDED",
                  f"Contrato Smart Split de la obra '{work.title}' (id {work.id}) terminado.")
            session.delete(contract)
            contract = None
    elif partner_name:
        split = (payload.primary_share_pct, payload.collaborator_share_pct)
        if split not in SPLITS_PERMITIDOS:
            bad("El Smart Split solo admite 50% / 50% o 60% / 40%.")
        # El pseudónimo se acepta con o sin "@" (en la base se guarda como "@autor").
        partner = session.exec(
            select(MangalaProfile).where(
                func.lower(func.ltrim(MangalaProfile.pen_name, "@")) == partner_name.lstrip("@").lower()
            )
        ).first()
        if not partner:
            bad("No encontramos a un Mangala con ese pseudónimo.", status.HTTP_404_NOT_FOUND)
        if partner.id == work.author_profile_id:
            bad("El co-autor debe ser otra persona: no puedes hacer dupla contigo.")
        if contract is None:
            contract = SmartSplitContract(work_id=work.id, primary_author_id=work.author_profile_id,
                                          collaborator_author_id=partner.id)
            accion = "SMART_SPLIT_CREATED"
        else:
            accion = "SMART_SPLIT_UPDATED"
        contract.collaborator_author_id = partner.id
        contract.primary_share_pct, contract.collaborator_share_pct = split
        contract.active = True
        session.add(contract)
        audit(session, current_user.id, accion,
              f"Obra '{work.title}' (id {work.id}): dupla con {partner.pen_name} {split[0]}% / {split[1]}%.")

    session.commit()
    session.refresh(work)
    if contract is not None:
        session.refresh(contract)
    return {"status": "updated", "work": work, "smart_split_contract": contract}


def _obra_del_glosario(work_id: int, user: User, session: Session) -> Work:
    work = session.get(Work, work_id)
    if not work:
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
    if not _es_dupla(work, user, session):
        bad("Solo el autor de la obra o su dupla pueden editar el glosario.", status.HTTP_403_FORBIDDEN)
    return work


def _datos_del_termino(payload: GlossaryTermRequest, work: Work, session: Session, term_id: Optional[int] = None):
    term = clean_text(payload.term, "El término", MAX_GLOSSARY_TERM)
    definition = clean_text(payload.definition, "La definición", MAX_GLOSSARY_DEFINITION)
    min_chapter = int_range(payload.min_chapter_number, "El capítulo desde el que se ve", 1, 10_000)
    repetido = session.exec(
        select(GlossaryTerm.id).where(
            GlossaryTerm.work_id == work.id,
            func.lower(GlossaryTerm.term) == term.lower(),
            GlossaryTerm.id != (term_id or 0),
        )
    ).first()
    if repetido:
        bad(f"«{term}» ya está en el glosario de esta obra.", status.HTTP_409_CONFLICT)
    return term, definition, min_chapter


@router.post("/{work_id}/glossary", status_code=status.HTTP_201_CREATED)
def create_glossary_term(
    work_id: int,
    payload: GlossaryTermRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W7 (HU-26): agrega un término al glosario sin spoilers (el lector lo ve desde `min_chapter_number`)."""
    work = _obra_del_glosario(work_id, current_user, session)
    total = session.exec(select(func.count(GlossaryTerm.id)).where(GlossaryTerm.work_id == work.id)).one()
    if total >= MAX_GLOSSARY_TERMS:
        bad(f"El glosario admite hasta {MAX_GLOSSARY_TERMS} términos por obra.")
    term, definition, min_chapter = _datos_del_termino(payload, work, session)
    item = GlossaryTerm(work_id=work.id, term=term, definition=definition, min_chapter_number=min_chapter)
    session.add(item)
    session.commit()
    session.refresh(item)
    return {"status": "created", "term": item}


@router.put("/{work_id}/glossary/{term_id}")
def update_glossary_term(
    work_id: int,
    term_id: int,
    payload: GlossaryTermRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W7 (HU-26): edita un término del glosario."""
    work = _obra_del_glosario(work_id, current_user, session)
    item = session.get(GlossaryTerm, term_id)
    if not item or item.work_id != work.id:
        bad("Término no encontrado.", status.HTTP_404_NOT_FOUND)
    item.term, item.definition, item.min_chapter_number = _datos_del_termino(payload, work, session, term_id)
    session.add(item)
    session.commit()
    session.refresh(item)
    return {"status": "updated", "term": item}


@router.delete("/{work_id}/glossary/{term_id}")
def delete_glossary_term(
    work_id: int,
    term_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W7 (HU-26): borra un término del glosario."""
    work = _obra_del_glosario(work_id, current_user, session)
    item = session.get(GlossaryTerm, term_id)
    if not item or item.work_id != work.id:
        bad("Término no encontrado.", status.HTTP_404_NOT_FOUND)
    session.delete(item)
    session.commit()
    return {"status": "deleted", "term_id": term_id}


# ==============================================================================
# Rutas de lectura para la App Móvil (M4 Ficha de Obra, M5A/M5B Lector, Reseñas)
# ==============================================================================


def _get_visible_work(work_id: int, user: Optional[User], session: Session) -> Work:
    """Obra visible para el usuario o 404; si el candado +16 la bloquea, 403."""
    work = session.get(Work, work_id)
    if not work or not is_work_visible(work, user, session):
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    if is_age_blocked(work, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta obra es +16 y no está disponible para tu cuenta.",
        )
    return work


def _latest_progress(session: Session, user: Optional[User], chapter_ids: List[int]):
    """Último registro de telemetría del usuario entre esos capítulos (para 'Seguir leyendo')."""
    if user is None or not chapter_ids:
        return None
    return session.exec(
        select(ReadingTelemetry)
        .where(
            ReadingTelemetry.user_id == user.id,
            ReadingTelemetry.chapter_id.in_(chapter_ids),
        )
        .order_by(ReadingTelemetry.updated_at.desc())
    ).first()


@router.get("/{work_id}")
def get_work_detail(
    work_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M4 (HU-06, HU-07, HU-19): Ficha completa de una obra.
    Incluye capítulos con su estado de acceso para el usuario (gratis / desbloqueado / costo),
    preventa física, merch, glosario, resumen de calificaciones y el progreso de lectura.
    """
    work = _get_visible_work(work_id, current_user, session)
    can_manage = is_author_or_admin(work, current_user, session)

    category = session.get(Category, work.category_id)
    tag_links = session.exec(select(WorkTag).where(WorkTag.work_id == work.id)).all()
    tags = [t.slug for t in (session.get(Tag, link.tag_id) for link in tag_links) if t]
    author = session.get(MangalaProfile, work.author_profile_id)

    chapters = session.exec(
        select(Chapter).where(Chapter.work_id == work.id).order_by(Chapter.chapter_number)
    ).all()
    now = datetime.utcnow()
    if not can_manage:
        chapters = [c for c in chapters if is_chapter_released(c, now)]
    chapter_ids = [c.id for c in chapters]

    page_counts = dict(
        session.exec(
            select(ChapterPage.chapter_id, func.count(ChapterPage.id))
            .where(ChapterPage.chapter_id.in_(chapter_ids))
            .group_by(ChapterPage.chapter_id)
        ).all()
    ) if chapter_ids else {}
    unlocked_ids = set()
    if current_user is not None and chapter_ids:
        unlocked_ids = set(
            session.exec(
                select(ChapterUnlock.chapter_id).where(
                    ChapterUnlock.user_id == current_user.id,
                    ChapterUnlock.chapter_id.in_(chapter_ids),
                )
            ).all()
        )

    chapter_list = []
    for c in chapters:
        free = is_chapter_free(c)
        chapter_list.append(
            {
                "id": c.id,
                "chapter_number": c.chapter_number,
                "title": c.title,
                "is_free": free,
                "token_cost": 0 if free else c.token_cost,
                # Fecha en que el estreno se libera gratis (cuenta regresiva del Fast-Pass en M4)
                "fast_pass_until": None if free else c.fast_pass_until,
                "is_unlocked": free or can_manage or c.id in unlocked_ids,
                "pages_count": int(page_counts.get(c.id, 0)),
                "published_at": c.published_at,
                **({"publication": chapter_publication(c, now)} if can_manage else {}),
            }
        )

    progress = _latest_progress(session, current_user, chapter_ids)
    progress_chapter = next((c for c in chapters if progress and c.id == progress.chapter_id), None)
    # Glosario sin spoilers: solo términos habilitados hasta el capítulo que el lector ya alcanzó.
    glossary_limit = progress_chapter.chapter_number if progress_chapter else 1

    return {
        "work": work,
        "category": category,
        "tags": tags,
        "author": public_profile(author),
        "content_warning": work.age_rating == "PLUS_16",
        "chapters": chapter_list,
        "presale_campaign": session.exec(
            select(PresaleCampaign).where(PresaleCampaign.work_id == work.id)
        ).first(),
        "merch_items": session.exec(select(MerchItem).where(MerchItem.work_id == work.id)).all(),
        "glossary_terms": session.exec(
            select(GlossaryTerm)
            .where(
                GlossaryTerm.work_id == work.id,
                GlossaryTerm.min_chapter_number <= glossary_limit,
            )
            .order_by(GlossaryTerm.min_chapter_number)
        ).all(),
        "rating": rating_summary(session, work.id),
        "progress": (
            {
                "chapter_id": progress.chapter_id,
                "chapter_number": progress_chapter.chapter_number if progress_chapter else None,
                "last_page_read": progress.last_page_read,
                "total_pages": progress.total_pages,
                "progress_pct": round(min(100.0, progress.scroll_pct)),
            }
            if progress
            else None
        ),
    }


def _readable_chapter(work_id: int, chapter_id: int, user: Optional[User], session: Session):
    """
    (obra, capítulo) si el usuario puede leerlo: obra visible (candado +16), capítulo publicado (el autor ve
    también sus borradores) y, si es de estreno, desbloqueado con Plumas. Si no: 404 / 401 / 402.
    """
    work = _get_visible_work(work_id, user, session)
    can_manage = is_author_or_admin(work, user, session)
    chapter = session.get(Chapter, chapter_id)
    if (
        not chapter
        or chapter.work_id != work.id
        or (not is_chapter_released(chapter) and not can_manage)
    ):
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")

    if not is_chapter_free(chapter) and not can_manage:
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Inicia sesión para leer los capítulos de estreno.",
            )
        unlocked = session.exec(
            select(ChapterUnlock).where(
                ChapterUnlock.user_id == user.id,
                ChapterUnlock.chapter_id == chapter.id,
            )
        ).first()
        if not unlocked:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Capítulo de estreno: desbloquéalo con {chapter.token_cost} Plumas para leerlo.",
            )
    return work, chapter


@router.get("/{work_id}/chapters/{chapter_id}")
def get_chapter_content(
    work_id: int,
    chapter_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M5A / M5B (HU-20, HU-22): Contenido de un capítulo para el lector.
    - Manga / Webtoon: páginas WebP en orden (las URL /media/... se sirven desde el mismo dominio).
    - Novela Ligera: texto Markdown.
    - Capítulos de estreno (4+): requieren sesión y desbloqueo con Plumas (HTTP 402 si falta).
    - Glosario sin spoilers: solo términos habilitados hasta este capítulo.
    """
    work, chapter = _readable_chapter(work_id, chapter_id, current_user, session)

    pages = session.exec(
        select(ChapterPage).where(ChapterPage.chapter_id == chapter.id).order_by(ChapterPage.page_number)
    ).all()
    siblings = session.exec(
        select(Chapter)
        .where(Chapter.work_id == work.id, released_chapters_clause())
        .order_by(Chapter.chapter_number)
    ).all()
    can_manage = is_author_or_admin(work, current_user, session)
    words = novel_word_count(chapter.novel_content_md) if work.format == "NOVELA_LIGERA" else None
    numbers = [c.chapter_number for c in siblings]
    prev_ch = next((c for c in reversed(siblings) if c.chapter_number < chapter.chapter_number), None)
    next_ch = next((c for c in siblings if c.chapter_number > chapter.chapter_number), None)
    progress = _latest_progress(session, current_user, [chapter.id])

    return {
        "work": {
            "id": work.id,
            "title": work.title,
            "format": work.format,
            "reading_dir": work.reading_dir,
            "age_rating": work.age_rating,
        },
        "chapter": {
            "id": chapter.id,
            "chapter_number": chapter.chapter_number,
            "title": chapter.title,
            "sha256_authorship_seal": chapter.sha256_authorship_seal,
        },
        "pages": [
            {
                "page_number": p.page_number,
                "image_url": p.image_webp_url,
                "width_px": p.width_px,
                "height_px": p.height_px,
                "is_double_spread": p.has_double_spread_warning,
                "image_variants": p.image_variants or {},
            }
            for p in pages
        ],
        "word_count": words,
        "reading_minutes": reading_minutes(words) if words else None,
        "poll": _poll_view(session, chapter, current_user, can_manage),
        "novel_content_md": chapter.novel_content_md,
        "glossary_terms": session.exec(
            select(GlossaryTerm).where(
                GlossaryTerm.work_id == work.id,
                GlossaryTerm.min_chapter_number <= chapter.chapter_number,
            )
        ).all(),
        "prev_chapter_id": prev_ch.id if prev_ch else None,
        "next_chapter_id": next_ch.id if next_ch else None,
        "is_last_chapter": bool(numbers) and chapter.chapter_number == max(numbers),
        "progress": (
            {"last_page_read": progress.last_page_read, "progress_pct": round(min(100.0, progress.scroll_pct))}
            if progress
            else None
        ),
    }


# ==============================================================================
# M5A / M5B (HU-20): comentarios por página. Los lee quien puede leer el capítulo; los escribe quien inició
# sesión y puede leerlo. Se pueden reportar con POST /api/reports (target_type PAGE_COMMENT) y SA2 los oculta.
# ==============================================================================
class PageCommentRequest(BaseModel):
    page_number: int
    text: str
    has_spoilers: bool = False


def _comment_author(session: Session, user_id: int) -> dict:
    user = session.get(User, user_id)
    if not user:
        return {"username": None, "avatar_url": None}
    return {"username": user.username, "avatar_url": user.avatar_url}


def _comment_row(session: Session, comment: PageComment, viewer: Optional[User]) -> dict:
    is_mine = bool(viewer and viewer.id == comment.user_id)
    return {
        "id": comment.id,
        "page_number": comment.page_number,
        "text": comment.text,
        "has_spoilers": comment.has_spoilers,
        "likes_count": comment.likes_count,
        "created_at": comment.created_at,
        "author": _comment_author(session, comment.user_id),
        "is_mine": is_mine,
        "can_delete": is_mine or bool(viewer and viewer.role == "SUPERADMIN"),
    }


def _max_anchor(session: Session, chapter: Chapter) -> int:
    pages = session.exec(select(func.count(ChapterPage.id)).where(ChapterPage.chapter_id == chapter.id)).one()
    return pages or MAX_NOVEL_ANCHOR


class PollVoteRequest(BaseModel):
    option_index: int


@router.post("/{work_id}/chapters/{chapter_id}/poll/vote")
def vote_chapter_poll(
    work_id: int,
    chapter_id: int,
    payload: PollVoteRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M5A / M5B (HU-03.2 DoD-4): responde la mini-encuesta del capítulo (una vez por lector) y devuelve los resultados."""
    work, chapter = _readable_chapter(work_id, chapter_id, current_user, session)
    poll = session.exec(select(ChapterPoll).where(ChapterPoll.chapter_id == chapter.id)).first()
    if not poll:
        bad("Este capítulo no tiene encuesta.", status.HTTP_404_NOT_FOUND)
    option = int_range(payload.option_index, "La opción", 0, len(poll.options) - 1)
    voted = session.exec(
        select(ChapterPollVote.id).where(ChapterPollVote.poll_id == poll.id, ChapterPollVote.user_id == current_user.id)
    ).first()
    if voted:
        bad("Ya respondiste esta encuesta.", status.HTTP_409_CONFLICT)
    session.add(ChapterPollVote(poll_id=poll.id, user_id=current_user.id, option_index=option))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        bad("Ya respondiste esta encuesta.", status.HTTP_409_CONFLICT)
    return _poll_view(session, chapter, current_user, is_author_or_admin(work, current_user, session))


class PublicationRequest(BaseModel):
    mode: str  # NOW | SCHEDULED | DRAFT
    scheduled_at: Optional[str] = None


def _unreleased_chapter(work_id: int, chapter_id: int, user: User, session: Session):
    """(obra, capítulo) de un borrador o capítulo programado del autor. Uno ya publicado responde 409."""
    work = session.get(Work, work_id)
    if not work:
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
    exigir_autoria(work, user, session)
    chapter = session.get(Chapter, chapter_id)
    if not chapter or chapter.work_id != work.id:
        bad("Capítulo no encontrado.", status.HTTP_404_NOT_FOUND)
    if chapter.moderation_status not in ("DRAFT", "PUBLISHED"):
        bad("Este capítulo está en moderación: espera la decisión del equipo de MangaLa.", status.HTTP_409_CONFLICT)
    if is_chapter_released(chapter):
        bad("Este capítulo ya está publicado: los lectores ya pueden leerlo.", status.HTTP_409_CONFLICT)
    return work, chapter


@router.put("/{work_id}/chapters/{chapter_id}/publication")
def update_chapter_publication(
    work_id: int,
    chapter_id: int,
    payload: PublicationRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W5A / W5B (HU-03.2 DoD-4): el autor publica ya, reprograma o vuelve a borrador un capítulo que los lectores
    todavía no ven. Un capítulo ya publicado no se puede despublicar (los lectores ya lo leyeron).
    """
    work, chapter = _unreleased_chapter(work_id, chapter_id, current_user, session)
    now = datetime.utcnow()
    mode = choice(payload.mode, PUBLISH_MODES, "El modo de publicación")
    if mode == "DRAFT":
        chapter.moderation_status = "DRAFT"
    else:
        chapter.moderation_status = "PUBLISHED"
        chapter.published_at = _scheduled_at(payload.scheduled_at or "", now) if mode == "SCHEDULED" else now
    session.add(chapter)
    audit(session, current_user.id, "CHAPTER_PUBLICATION",
          f"{work.title} · cap. {chapter.chapter_number}: {mode}"
          + (f" ({chapter.published_at.isoformat(timespec='minutes')} UTC)" if mode == "SCHEDULED" else ""))
    session.commit()
    session.refresh(chapter)
    return {"publication": chapter_publication(chapter), "chapter": _chapter_summary(session, chapter, True, now)}


@router.delete("/{work_id}/chapters/{chapter_id}")
def delete_unreleased_chapter(
    work_id: int,
    chapter_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W5A / W5B: borra un borrador o un capítulo programado (con sus páginas y su encuesta). Uno publicado, nunca."""
    work, chapter = _unreleased_chapter(work_id, chapter_id, current_user, session)
    for model, column in ((TokenLedger, TokenLedger.related_chapter_id), (CreatorEarning, CreatorEarning.chapter_id),
                          (ChapterUnlock, ChapterUnlock.chapter_id), (TournamentVote, TournamentVote.chapter_id),
                          (EditorialModerationLog, EditorialModerationLog.chapter_id), (PanelClip, PanelClip.chapter_id),
                          (OfflineEncryptedDownload, OfflineEncryptedDownload.chapter_id)):
        if session.exec(select(model.id).where(column == chapter.id)).first():
            bad("Este capítulo ya tiene movimientos registrados y no se puede borrar.", status.HTTP_409_CONFLICT)
    pages = session.exec(select(ChapterPage).where(ChapterPage.chapter_id == chapter.id)).all()
    urls = [p.image_webp_url for p in pages]
    poll = session.exec(select(ChapterPoll).where(ChapterPoll.chapter_id == chapter.id)).first()
    if poll:
        for vote in session.exec(select(ChapterPollVote).where(ChapterPollVote.poll_id == poll.id)).all():
            session.delete(vote)
        session.flush()
        session.delete(poll)
    for model in (PageComment, ReadingTelemetry):
        for row in session.exec(select(model).where(model.chapter_id == chapter.id)).all():
            session.delete(row)
    for page in pages:
        session.delete(page)
    session.flush()
    number = chapter.chapter_number
    session.delete(chapter)
    audit(session, current_user.id, "CHAPTER_DELETED", f"{work.title} · cap. {number} (sin publicar)")
    session.commit()
    for url in urls:
        delete_uploaded(url)
    return {"status": "deleted", "chapter_number": number}


@router.get("/{work_id}/chapters/{chapter_id}/comments")
def list_page_comments(
    work_id: int,
    chapter_id: int,
    page_number: Optional[int] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M5A (HU-20): comentarios visibles del capítulo (o de una página con ?page_number=), del más antiguo al
    más nuevo, y cuántos hay por página (para el contador sobre cada página). has_spoilers → la App los difumina.
    """
    _, chapter = _readable_chapter(work_id, chapter_id, current_user, session)
    limit, offset = page_params(limit, offset, max_limit=200)
    visible = (PageComment.chapter_id == chapter.id, PageComment.is_hidden_by_admin == False)  # noqa: E712
    counts = session.exec(
        select(PageComment.page_number, func.count(PageComment.id)).where(*visible).group_by(PageComment.page_number)
    ).all()
    query = select(PageComment).where(*visible)
    if page_number is not None:
        query = query.where(PageComment.page_number == page_number)
    total = session.exec(select(func.count()).select_from(query.subquery())).one()
    comments = session.exec(
        query.order_by(PageComment.page_number, PageComment.created_at, PageComment.id).offset(offset).limit(limit)
    ).all()
    return {
        "chapter_id": chapter.id,
        "total": total,
        "counts_by_page": {str(page): count for page, count in counts},
        "comments": [_comment_row(session, c, current_user) for c in comments],
    }


@router.post("/{work_id}/chapters/{chapter_id}/comments", status_code=status.HTTP_201_CREATED)
def create_page_comment(
    work_id: int,
    chapter_id: int,
    payload: PageCommentRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M5A (HU-20): comenta una página (máximo 500 caracteres; 20 comentarios cada 10 minutos por cuenta)."""
    _, chapter = _readable_chapter(work_id, chapter_id, current_user, session)
    page_number = int_range(payload.page_number, "La página", 1, _max_anchor(session, chapter))
    text = clean_text(payload.text, "El comentario", MAX_COMMENT_CHARS)
    check_rate(session, PageComment, PageComment.user_id, current_user.id, COMMENTS_PER_WINDOW, COMMENT_WINDOW,
               "Comentaste demasiado seguido. Espera unos minutos.")
    comment = PageComment(user_id=current_user.id, chapter_id=chapter.id, page_number=page_number, text=text,
                          has_spoilers=payload.has_spoilers)
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return {"status": "created", "comment": _comment_row(session, comment, current_user)}


@router.delete("/{work_id}/chapters/{chapter_id}/comments/{comment_id}")
def delete_page_comment(
    work_id: int,
    chapter_id: int,
    comment_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M5A (HU-20): borra un comentario propio (el SuperAdmin puede borrar cualquiera; queda en la bitácora)."""
    comment = session.get(PageComment, comment_id)
    chapter = session.get(Chapter, chapter_id)
    if not comment or comment.chapter_id != chapter_id or not chapter or chapter.work_id != work_id:
        raise HTTPException(status_code=404, detail="Comentario no encontrado.")
    if comment.user_id != current_user.id:
        if current_user.role != "SUPERADMIN":
            bad("Solo puedes borrar tus propios comentarios.", status.HTTP_403_FORBIDDEN)
        audit(session, current_user.id, "PAGE_COMMENT_DELETED",
              f"Comentario {comment.id} (cap. {chapter.chapter_number}, pág. {comment.page_number}) borrado por el SuperAdmin.",
              target_user_id=comment.user_id, severity="WARN")
    session.delete(comment)
    session.commit()
    return {"status": "deleted", "comment_id": comment_id}


@router.get("/{work_id}/comments")
def list_work_comments_for_author(
    work_id: int,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W5 (HU-20): el autor (o co-autor, o el SuperAdmin) ve los comentarios más recientes de los lectores en todos
    los capítulos de su obra, para responder o reportarlos (POST /api/reports, target_type PAGE_COMMENT).
    """
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)
    limit, offset = page_params(limit, offset, max_limit=100)
    rows = session.exec(
        select(PageComment, Chapter)
        .join(Chapter, Chapter.id == PageComment.chapter_id)
        .where(Chapter.work_id == work.id, PageComment.is_hidden_by_admin == False)  # noqa: E712
        .order_by(PageComment.created_at.desc(), PageComment.id.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return {
        "work_id": work.id,
        "comments": [
            {**_comment_row(session, comment, current_user), "chapter_id": chapter.id,
             "chapter_number": chapter.chapter_number, "chapter_title": chapter.title}
            for comment, chapter in rows
        ],
    }


@router.get("/{work_id}/reviews")
def get_work_reviews(
    work_id: int,
    limit: int = 30,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """M4 / M7 (HU-08.1, HU-28): Reseñas visibles con marca de spoiler e histograma de calificaciones."""
    work = _get_visible_work(work_id, current_user, session)
    votes = session.exec(
        select(TournamentVote)
        .where(
            TournamentVote.work_id == work.id,
            TournamentVote.is_hidden_by_admin == False,  # noqa: E712
            TournamentVote.is_quarantined == False,  # noqa: E712  (HU-36: se ve cuando el SuperAdmin lo acepta)
            TournamentVote.review_text != "",
        )
        # HU-24: las reseñas que destacó el autor van primero.
        .order_by(TournamentVote.featured_by_author_at.is_(None), TournamentVote.created_at.desc())
        .limit(max(1, min(limit, 100)))
    ).all()
    reviews = []
    for v in votes:
        reviewer = session.get(User, v.user_id)
        reviews.append(
            {
                "id": v.id,
                "stars": v.stars,
                "review_text": v.review_text,
                "has_spoilers": v.has_spoilers,
                "likes_count": v.likes_count,
                "created_at": v.created_at,
                "author_username": reviewer.username if reviewer else None,
                "reviewer_country": reviewer.country_code if reviewer else None,
                "is_featured": v.featured_by_author_at is not None,
            }
        )
    return {"rating": rating_summary(session, work.id), "reviews": reviews}


MAX_FEATURED_REVIEWS = 3


class FeatureReviewRequest(BaseModel):
    featured: bool = True


@router.put("/{work_id}/reviews/{review_id}/feature")
def feature_work_review(
    work_id: int,
    review_id: int,
    payload: FeatureReviewRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W3 (HU-24): el autor (o su dupla) destaca una reseña visible de su obra, o le quita el destacado.
    Máximo 3 destacadas por obra; M4 y M7 las muestran primero. El texto de la reseña nunca se edita.
    """
    work = session.get(Work, work_id)
    if not work:
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
    if not _es_dupla(work, current_user, session):
        bad("Solo el autor de la obra o su dupla pueden destacar reseñas.", status.HTTP_403_FORBIDDEN)
    vote = session.get(TournamentVote, review_id)
    if (not vote or vote.work_id != work.id or vote.is_hidden_by_admin or vote.is_quarantined
            or not (vote.review_text or "").strip()):
        bad("Reseña no encontrada.", status.HTTP_404_NOT_FOUND)
    if payload.featured and vote.featured_by_author_at is None:
        total = session.exec(
            select(func.count(TournamentVote.id)).where(
                TournamentVote.work_id == work.id, TournamentVote.featured_by_author_at.is_not(None)
            )
        ).one()
        if total >= MAX_FEATURED_REVIEWS:
            bad(f"Puedes destacar hasta {MAX_FEATURED_REVIEWS} reseñas. Quita una antes de destacar otra.",
                status.HTTP_409_CONFLICT)
        vote.featured_by_author_at = datetime.utcnow()
    elif not payload.featured:
        vote.featured_by_author_at = None
    session.add(vote)
    session.commit()
    return {"status": "updated", "review_id": vote.id, "is_featured": vote.featured_by_author_at is not None}


class EnrollWorkRequest(BaseModel):
    tournament_id: int


# Liga Novatos (HU-07.1, DoD-2): primera obra del autor o sus primeros 3 meses como Mangala.
NOVATOS_DIAS_DESDE_ACTIVACION = 90


def _cumple_liga_novatos(session: Session, work: Work) -> bool:
    profile = session.get(MangalaProfile, work.author_profile_id)
    if profile and profile.created_at >= datetime.utcnow() - timedelta(days=NOVATOS_DIAS_DESDE_ACTIVACION):
        return True
    obras_anteriores = session.exec(
        select(func.count(Work.id)).where(
            Work.author_profile_id == work.author_profile_id,
            Work.id != work.id,
            Work.moderation_status == "PUBLISHED",
            Work.created_at < work.created_at,
        )
    ).one()
    return obras_anteriores == 0


def _motivo_no_inscribible(session: Session, work: Work, tournament: Optional[TournamentEdition], now: datetime):
    """(mensaje, código HTTP) si la obra no puede inscribirse en ese torneo; None si sí puede (HU-21)."""
    if work.moderation_status != "PUBLISHED":
        return ("Solo las obras publicadas pueden inscribirse en el Torneo.", status.HTTP_400_BAD_REQUEST)
    if tournament is None:
        return ("Torneo no encontrado.", status.HTTP_404_NOT_FOUND)
    if tournament.status not in ("ACTIVE", "SCHEDULED"):
        return (f"El torneo no está abierto para inscripciones (estado: {tournament.status}).", status.HTTP_400_BAD_REQUEST)
    if now >= tournament.genre_freeze_at:
        return ("El periodo de inscripciones ha concluido (congelación de catálogo activa).", status.HTTP_400_BAD_REQUEST)
    if tournament.format != "ALL" and work.format != tournament.format:
        return (f"Esta edición del torneo es exclusiva para formato {tournament.format} (la obra es {work.format}).",
                status.HTTP_400_BAD_REQUEST)
    # Reglas de liga (HU-07.1, DoD-2)
    if work.is_tournament_winner:
        return ("Esta obra ya ganó un Torneo Mensual: no puede volver a inscribirse.", status.HTTP_400_BAD_REQUEST)
    if tournament.league == "NOVATOS":
        if not _cumple_liga_novatos(session, work):
            return ("La Liga Novatos es para la primera obra del autor o sus primeros 3 meses como Mangala.",
                    status.HTTP_400_BAD_REQUEST)
    elif tournament.league == "SERIALIZADOS":
        ch_count = session.exec(
            select(func.count(Chapter.id)).where(Chapter.work_id == work.id, released_chapters_clause(now))
        ).one()
        if ch_count < 2 and work.format != "ONE_SHOT":
            return ("Para competir en Liga Serializados la obra debe contar con al menos 2 capítulos.",
                    status.HTTP_400_BAD_REQUEST)
    if work.format == "NOVELA_LIGERA":  # HU-03.3 DoD-2: cada capítulo cuenta con 800 palabras o más
        texts = session.exec(
            select(Chapter.novel_content_md).where(Chapter.work_id == work.id, released_chapters_clause(now))
        ).all()
        if not any(novel_word_count(t) >= NOVEL_MIN_WORDS for t in texts):
            return (f"Para competir, la novela necesita al menos un capítulo publicado de {NOVEL_MIN_WORDS} palabras o más.",
                    status.HTTP_400_BAD_REQUEST)
    existing = session.exec(
        select(TournamentEnrollment.id).where(
            TournamentEnrollment.tournament_id == tournament.id,
            TournamentEnrollment.work_id == work.id,
        )
    ).first()
    if existing:
        return ("La obra ya está inscrita en este torneo.", status.HTTP_409_CONFLICT)
    return None


@router.get("/{work_id}/tournaments")
def list_enrollment_options(
    work_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W4 (HU-21): torneos abiertos (ACTIVE o SCHEDULED antes de la congelación) y dónde ya compite la obra.
    Cada torneo dice si la obra puede inscribirse y, si no, por qué; así el autor no adivina las reglas de liga.
    """
    work = session.get(Work, work_id)
    if not work:
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
    exigir_autoria(work, current_user, session)
    now = datetime.utcnow()
    enrolled_ids = {
        e.tournament_id: e
        for e in session.exec(select(TournamentEnrollment).where(TournamentEnrollment.work_id == work.id)).all()
    }
    editions = session.exec(
        select(TournamentEdition)
        .where(TournamentEdition.status.in_(("ACTIVE", "SCHEDULED")))
        .order_by(TournamentEdition.starts_at)
    ).all()
    options = []
    for t in editions:
        enrollment = enrolled_ids.get(t.id)
        problema = None if enrollment else _motivo_no_inscribible(session, work, t, now)
        if enrollment is None and now >= t.genre_freeze_at:
            continue  # ya cerró inscripciones y la obra no está: no hace falta listarlo
        options.append({
            "id": t.id,
            "name": t.name,
            "league": t.league,
            "format": t.format,
            "status": t.status,
            "starts_at": t.starts_at,
            "ends_at": t.ends_at,
            "genre_freeze_at": t.genre_freeze_at,
            "enrolled": enrollment is not None,
            "is_disqualified": bool(enrollment and enrollment.is_disqualified),
            "can_enroll": enrollment is None and problema is None,
            "reason": problema[0] if problema else None,
        })
    return {"work_id": work.id, "moderation_status": work.moderation_status, "tournaments": options}


@router.post("/{work_id}/enroll", status_code=status.HTTP_201_CREATED)
def enroll_work_in_tournament(
    work_id: int,
    payload: EnrollWorkRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W4 / M3 (HU-21): Inscribe una obra publicada en una edición activa o programada del Torneo Mensual.
    Valida autoría, estado publicado, compatibilidad de formato y reglas de liga.
    """
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)

    tournament = session.get(TournamentEdition, payload.tournament_id)
    if work.moderation_status == "PUBLISHED" and not tournament:
        bad("Torneo no encontrado.", status.HTTP_404_NOT_FOUND)

    now = datetime.utcnow()
    problema = _motivo_no_inscribible(session, work, tournament, now)
    if problema:
        bad(problema[0], problema[1])

    enrollment = TournamentEnrollment(
        tournament_id=tournament.id,
        work_id=work.id,
        verified_votes=0,
        verified_readers=0,
        retention_rate=0.0,
        rating_avg=0.0,
        editorial_score=0.0,
        final_score=0.0,
        enrolled_at=now,
    )
    session.add(enrollment)
    audit(
        session,
        current_user.id,
        "TOURNAMENT_WORK_ENROLLED",
        f"Obra #{work.id} ('{work.title}') inscrita en Torneo #{tournament.id} ('{tournament.name}', Liga {tournament.league}).",
    )
    try:
        session.commit()
    except IntegrityError:
        # Dos inscripciones simultáneas de la misma obra: la base deja pasar solo una.
        session.rollback()
        bad("La obra ya está inscrita en este torneo.", status.HTTP_409_CONFLICT)
    session.refresh(enrollment)
    return {
        "status": "enrolled",
        "tournament_id": tournament.id,
        "work_id": work.id,
        "enrollment": enrollment,
    }

