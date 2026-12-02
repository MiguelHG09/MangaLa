import hashlib
import re
from datetime import datetime, timedelta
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
    ChapterUnlock,
    GlossaryTerm,
    MangalaProfile,
    MerchItem,
    PageComment,
    PresaleCampaign,
    ReadingTelemetry,
    SmartSplitContract,
    Tag,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    Work,
    WorkTag,
)
from ..media import delete_uploaded, read_upload, save_image
from ..validation import audit, bad, check_rate, clean_text, int_range, optional_text, page_params
from ..visibility import (
    is_age_blocked,
    is_author_or_admin,
    is_chapter_free,
    is_work_visible,
    public_profile,
    rating_summary,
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


class CreateWorkRequest(BaseModel):
    title: str
    format: str = "MANGA_COMIC"  # MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    reading_dir: str = "RTL"  # RTL | LTR
    age_rating: str = "PLUS_16"  # ATP | PLUS_13 | PLUS_16
    category_slug: str = "fantasia-mesoamericana"
    tags: List[str] = ["#MitologíaMaya", "#Nahual", "#Acción"]
    synopsis: str
    submit_to_review: bool = True


class CollabSettingsRequest(BaseModel):
    partner_pen_name: str = "@elena_gt"
    primary_share_pct: int = 50
    collaborator_share_pct: int = 50
    hiatus_active: bool = False
    hiatus_return_note: Optional[str] = "15 de Noviembre · Cap. 6"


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
        chapters = session.exec(
            select(Chapter).where(Chapter.work_id == w.id).order_by(Chapter.chapter_number)
        ).all()
        presale = session.exec(
            select(PresaleCampaign).where(PresaleCampaign.work_id == w.id)
        ).first()
        merch = session.exec(
            select(MerchItem).where(MerchItem.work_id == w.id)
        ).all()
        glossary = session.exec(
            select(GlossaryTerm).where(GlossaryTerm.work_id == w.id)
        ).all()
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
    """W4: Crea una obra en 3FN (entra en IN_REVIEW para moderación de SuperAdmin en SA2) e inserta sus relaciones en work_tags."""
    if payload.age_rating == "PLUS_18":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Contenido +18 / NSFW está prohibido en MangaLa.",
        )

    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Primero debes activar tu perfil Mangala en W2.",
        )

    category = session.exec(
        select(Category).where(Category.slug == payload.category_slug)
    ).first()
    if not category:
        category = session.exec(select(Category)).first()

    base_slug = re.sub(r"[^a-z0-9]+", "-", payload.title.lower()).strip("-")
    work = Work(
        author_profile_id=profile.id,
        category_id=category.id if category else 1,
        title=payload.title,
        slug=f"{base_slug}-{profile.id}",
        format=payload.format,
        reading_dir="LTR" if payload.format != "MANGA_COMIC" else payload.reading_dir,
        age_rating=payload.age_rating,
        synopsis=payload.synopsis,
        moderation_status="IN_REVIEW" if payload.submit_to_review else "DRAFT",
        verified_votes_count=0,
        verified_readers_count=1,
        is_tournament_winner=False,
        boost_48h_active=True,
    )
    session.add(work)
    session.commit()
    session.refresh(work)

    for raw_tag in payload.tags:
        slug = raw_tag if raw_tag.startswith("#") else f"#{raw_tag}"
        tag_obj = session.exec(select(Tag).where(Tag.slug == slug)).first()
        if not tag_obj:
            tag_obj = Tag(slug=slug, display_name=slug.lstrip("#"), tag_type="THEME")
            session.add(tag_obj)
            session.commit()
            session.refresh(tag_obj)
        session.add(WorkTag(work_id=work.id, tag_id=tag_obj.id))
    session.commit()

    return {"status": "created", "work": work, "tags": payload.tags}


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
    files: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W5A / W5B (HU-14/15/16): publica un capítulo. Manga y webtoon: de 1 a 60 páginas JPG/PNG/WebP (PDF rechazado),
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
    token_cost = int_range(token_cost, "El costo en Tokens", 1, MAX_CHAPTER_TOKEN_COST) if requires_tokens else 0
    is_novel = work.format == "NOVELA_LIGERA"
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
            moderation_status="PUBLISHED",
        )
        session.add(chapter)
        session.flush()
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

    return {
        "status": "published",
        "sha256_authorship_seal": chapter.sha256_authorship_seal,
        "webp_pages_count": len(saved_pages),
        "chapter": chapter,
    }


@router.put("/{work_id}/collab")
def update_collab_and_hiatus(
    work_id: int,
    payload: CollabSettingsRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W7: Actualiza contrato Smart Split en smart_split_contracts (3FN) y Modo Pausa Ética."""
    if payload.primary_share_pct + payload.collaborator_share_pct != 100:
        raise HTTPException(
            status_code=400, detail="La suma del Smart Split debe ser exactamente 100%."
        )
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)

    work.hiatus_active = payload.hiatus_active
    work.hiatus_return_note = payload.hiatus_return_note
    session.add(work)

    partner = session.exec(
        select(MangalaProfile).where(MangalaProfile.pen_name == payload.partner_pen_name)
    ).first()
    contract = session.exec(
        select(SmartSplitContract).where(SmartSplitContract.work_id == work_id)
    ).first()
    if contract and partner:
        contract.collaborator_author_id = partner.id
        contract.primary_share_pct = payload.primary_share_pct
        contract.collaborator_share_pct = payload.collaborator_share_pct
        session.add(contract)

    session.commit()
    return {"status": "updated", "work": work, "smart_split_contract": contract}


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
    if not can_manage:
        chapters = [c for c in chapters if c.moderation_status == "PUBLISHED"]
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
    también sus borradores) y, si es de estreno, desbloqueado con Tokens. Si no: 404 / 401 / 402.
    """
    work = _get_visible_work(work_id, user, session)
    can_manage = is_author_or_admin(work, user, session)
    chapter = session.get(Chapter, chapter_id)
    if (
        not chapter
        or chapter.work_id != work.id
        or (chapter.moderation_status != "PUBLISHED" and not can_manage)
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
                detail=f"Capítulo de estreno: desbloquéalo con {chapter.token_cost} Tokens para leerlo.",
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
    - Capítulos de estreno (4+): requieren sesión y desbloqueo con Tokens (HTTP 402 si falta).
    - Glosario sin spoilers: solo términos habilitados hasta este capítulo.
    """
    work, chapter = _readable_chapter(work_id, chapter_id, current_user, session)

    pages = session.exec(
        select(ChapterPage).where(ChapterPage.chapter_id == chapter.id).order_by(ChapterPage.page_number)
    ).all()
    siblings = session.exec(
        select(Chapter)
        .where(Chapter.work_id == work.id, Chapter.moderation_status == "PUBLISHED")
        .order_by(Chapter.chapter_number)
    ).all()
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
            }
            for p in pages
        ],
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
        .order_by(TournamentVote.created_at.desc())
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
            }
        )
    return {"rating": rating_summary(session, work.id), "reviews": reviews}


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

    if work.moderation_status != "PUBLISHED":
        bad("Solo las obras publicadas pueden inscribirse en el Torneo.", status.HTTP_400_BAD_REQUEST)

    tournament = session.get(TournamentEdition, payload.tournament_id)
    if not tournament:
        bad("Torneo no encontrado.", status.HTTP_404_NOT_FOUND)

    now = datetime.utcnow()
    if tournament.status not in ("ACTIVE", "SCHEDULED"):
        bad(f"El torneo no está abierto para inscripciones (estado: {tournament.status}).", status.HTTP_400_BAD_REQUEST)

    if now >= tournament.genre_freeze_at:
        bad("El periodo de inscripciones ha concluido (congelación de catálogo activa).", status.HTTP_400_BAD_REQUEST)

    # Validar formato
    if tournament.format != "ALL" and work.format != tournament.format:
        bad(f"Esta edición del torneo es exclusiva para formato {tournament.format} (la obra es {work.format}).", status.HTTP_400_BAD_REQUEST)

    # Validar reglas de liga (HU-07.1, DoD-2)
    if work.is_tournament_winner:
        bad("Esta obra ya ganó un Torneo Mensual: no puede volver a inscribirse.", status.HTTP_400_BAD_REQUEST)
    if tournament.league == "NOVATOS":
        if not _cumple_liga_novatos(session, work):
            bad("La Liga Novatos es para la primera obra del autor o sus primeros 3 meses como Mangala.",
                status.HTTP_400_BAD_REQUEST)
    elif tournament.league == "SERIALIZADOS":
        ch_count = session.exec(select(func.count(Chapter.id)).where(Chapter.work_id == work.id)).one()
        if ch_count < 2 and work.format != "ONE_SHOT":
            bad("Para competir en Liga Serializados la obra debe contar con al menos 2 capítulos.", status.HTTP_400_BAD_REQUEST)

    # Validar que no esté ya inscrita
    existing = session.exec(
        select(TournamentEnrollment).where(
            TournamentEnrollment.tournament_id == tournament.id,
            TournamentEnrollment.work_id == work.id,
        )
    ).first()
    if existing:
        bad("La obra ya está inscrita en este torneo.", status.HTTP_409_CONFLICT)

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

