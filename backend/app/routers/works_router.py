import hashlib
import os
import re
from datetime import datetime, timedelta
from io import BytesIO
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from PIL import Image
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
from ..validation import audit, bad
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

MEDIA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "media")
os.makedirs(MEDIA_DIR, exist_ok=True)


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
    """W5A: Sube un capítulo rechazando .PDF, convirtiendo a .webp y guardando cada página en chapter_pages (3FN)."""
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    exigir_autoria(work, current_user, session)

    hasher = hashlib.sha256()
    hasher.update(f"{work_id}:{chapter_number}:{title}:{novel_content_md}".encode("utf-8"))

    processed_pages = []
    for idx, upload in enumerate(files, start=1):
        filename = (upload.filename or "").lower()
        if filename.endswith(".pdf") or upload.content_type == "application/pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Archivo PDF rechazado: MangaLa prohíbe subir PDFs. Sube imágenes JPG/PNG/WebP por página.",
            )

        raw_bytes = await upload.read()
        hasher.update(raw_bytes)

        img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        width_px, height_px = img.size
        webp_filename = f"work_{work_id}_ch_{chapter_number}_p_{idx:02d}.webp"
        webp_path = os.path.join(MEDIA_DIR, webp_filename)
        img.save(webp_path, format="WEBP", quality=85, optimize=True)
        size_kb = max(1, os.path.getsize(webp_path) // 1024)
        processed_pages.append((idx, f"/media/{webp_filename}", width_px, height_px, size_kb))

    sha256_seal = hasher.hexdigest()
    chapter = Chapter(
        work_id=work_id,
        chapter_number=chapter_number,
        title=title,
        requires_tokens=requires_tokens,
        token_cost=token_cost if requires_tokens else 0,
        novel_content_md=novel_content_md,
        sha256_authorship_seal=sha256_seal,
        moderation_status="PUBLISHED",
    )
    session.add(chapter)
    session.commit()
    session.refresh(chapter)

    for page_num, url, w_px, h_px, kb in processed_pages:
        session.add(
            ChapterPage(
                chapter_id=chapter.id,
                page_number=page_num,
                image_webp_url=url,
                width_px=w_px,
                height_px=h_px,
                file_size_kb=kb,
                has_double_spread_warning=(w_px > h_px),
                retention_pct=100,
            )
        )
    session.commit()

    return {
        "status": "published",
        "sha256_authorship_seal": sha256_seal,
        "webp_pages_count": len(processed_pages),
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
    work = _get_visible_work(work_id, current_user, session)
    can_manage = is_author_or_admin(work, current_user, session)

    chapter = session.get(Chapter, chapter_id)
    if (
        not chapter
        or chapter.work_id != work.id
        or (chapter.moderation_status != "PUBLISHED" and not can_manage)
    ):
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")

    if not is_chapter_free(chapter) and not can_manage:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Inicia sesión para leer los capítulos de estreno.",
            )
        unlocked = session.exec(
            select(ChapterUnlock).where(
                ChapterUnlock.user_id == current_user.id,
                ChapterUnlock.chapter_id == chapter.id,
            )
        ).first()
        if not unlocked:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=f"Capítulo de estreno: desbloquéalo con {chapter.token_cost} Tokens para leerlo.",
            )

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

