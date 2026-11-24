import hashlib
import os
import re
from io import BytesIO
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from PIL import Image
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import (
    Category,
    Chapter,
    ChapterPage,
    GlossaryTerm,
    MangalaProfile,
    MerchItem,
    PresaleCampaign,
    SmartSplitContract,
    Tag,
    TournamentEnrollment,
    User,
    Work,
    WorkTag,
)

router = APIRouter(
    prefix="/api/works",
    tags=["3. Catálogo 3FN, Creación de Obra, #Tags y Subida WebP sin PDF (W4, W5A, W7, M2, M4, M7)"],
)

MEDIA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "media")
os.makedirs(MEDIA_DIR, exist_ok=True)


def exigir_autoria(work: Work, user: User, session: Session) -> None:
    """Solo el autor de la obra (su perfil Mangala) o un SUPERADMIN pueden modificarla."""
    if user.role == "SUPERADMIN":
        return
    perfil = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == user.id)
    ).first()
    if not perfil or perfil.id != work.author_profile_id:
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
    session: Session = Depends(get_session),
):
    """M2 / M3 / M4 / M7 / W1: Lista obras uniendo sus tablas normalizadas (3FN). Por defecto solo PUBLISHED para lectores."""
    works = session.exec(select(Work)).all()
    result = []
    for w in works:
        if moderation_status and moderation_status != "ALL" and w.moderation_status != moderation_status:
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
                "author": author,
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
