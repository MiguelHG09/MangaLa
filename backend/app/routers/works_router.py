import hashlib
import json
import os
from io import BytesIO
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from PIL import Image
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import Chapter, MangalaProfile, User, Work

router = APIRouter(
    prefix="/api/works",
    tags=["3. Catálogo, Creación de Obra, #Tags y Subida WebP sin PDF (W4, W5A, W7, M2, M4, M7)"],
)

MEDIA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "media")
os.makedirs(MEDIA_DIR, exist_ok=True)


class CreateWorkRequest(BaseModel):
    title: str
    format: str = "MANGA_COMIC"  # MANGA_COMIC | WEBTOON | NOVELA_LIGERA
    reading_dir: str = "RTL"  # RTL | LTR
    age_rating: str = "PLUS_16"  # ATP | PLUS_13 | PLUS_16
    main_genre: str = "Fantasía Mesoamericana / Acción"
    tags: List[str] = ["#MitologíaMaya", "#Nahual", "#Acción"]
    synopsis: str
    league: str = "NOVATOS"


class CollabSettingsRequest(BaseModel):
    partner_handle: str = "@elena_gt"
    author_pct: int = 50
    partner_pct: int = 50
    hiatus_active: bool = False
    hiatus_return_date: Optional[str] = None


@router.get("")
def list_works(
    format: Optional[str] = None,
    tag: Optional[str] = None,
    session: Session = Depends(get_session),
):
    """M2 / M3 / M7 / W1: Lista obras y las filtra por Formato (Manga / Cómic, Webtoon, Novela) o #Tags."""
    works = session.exec(select(Work)).all()
    result = []
    for w in works:
        if format and w.format != format:
            continue
        if tag and tag.lower() not in w.tags_csv.lower():
            continue
        author = session.get(MangalaProfile, w.author_profile_id)
        chapters = session.exec(
            select(Chapter).where(Chapter.work_id == w.id).order_by(Chapter.chapter_number)
        ).all()
        result.append(
            {
                "work": w,
                "tags": [t.strip() for t in w.tags_csv.split(",") if t.strip()],
                "author": author,
                "chapters": chapters,
            }
        )
    return result


@router.post("")
def create_work(
    payload: CreateWorkRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W4: Crea una obra en el Mangala Web Studio y la publica inmediatamente hacia la App Móvil."""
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

    work = Work(
        author_profile_id=profile.id,
        title=payload.title,
        format=payload.format,
        reading_dir="LTR" if payload.format != "MANGA_COMIC" else payload.reading_dir,
        age_rating=payload.age_rating,
        main_genre=payload.main_genre,
        tags_csv=",".join(payload.tags),
        synopsis=payload.synopsis,
        league=payload.league,
        is_tournament_winner=False,
        presale_reserved_copies=0,
        boost_48h_active=True,
    )
    session.add(work)
    session.commit()
    session.refresh(work)
    return {"status": "created", "work": work}


@router.post("/{work_id}/chapters")
async def upload_chapter(
    work_id: int,
    chapter_number: int = Form(...),
    title: str = Form(...),
    requires_tokens: bool = Form(True),
    token_cost: int = Form(15),
    novel_text: str = Form(""),
    files: List[UploadFile] = File(default=[]),
    session: Session = Depends(get_session),
):
    """W5A: Sube un capítulo rechazando archivos .PDF, convirtiendo imágenes a .webp y generando sello SHA-256."""
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")

    saved_pages: List[str] = []
    hasher = hashlib.sha256()
    hasher.update(f"{work_id}:{chapter_number}:{title}:{novel_text}".encode("utf-8"))

    for idx, upload in enumerate(files, start=1):
        filename = (upload.filename or "").lower()
        if filename.endswith(".pdf") or upload.content_type == "application/pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Archivo PDF rechazado: MangaLa prohíbe subir PDFs. Sube imágenes JPG/PNG/WebP por página.",
            )

        raw_bytes = await upload.read()
        hasher.update(raw_bytes)

        # Convertir imagen a .webp optimizado para el lector móvil
        img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        webp_filename = f"work_{work_id}_ch_{chapter_number}_p_{idx:02d}.webp"
        webp_path = os.path.join(MEDIA_DIR, webp_filename)
        img.save(webp_path, format="WEBP", quality=85, optimize=True)
        saved_pages.append(f"/media/{webp_filename}")

    sha256_seal = hasher.hexdigest()
    chapter = Chapter(
        work_id=work_id,
        chapter_number=chapter_number,
        title=title,
        requires_tokens=requires_tokens,
        token_cost=token_cost if requires_tokens else 0,
        pages_json=json.dumps(saved_pages),
        novel_text=novel_text,
        sha256_authorship_seal=sha256_seal,
    )
    session.add(chapter)
    session.commit()
    session.refresh(chapter)

    return {
        "status": "published",
        "sha256_authorship_seal": sha256_seal,
        "webp_pages_count": len(saved_pages),
        "chapter": chapter,
    }


@router.put("/{work_id}/collab")
def update_collab_and_hiatus(
    work_id: int,
    payload: CollabSettingsRequest,
    session: Session = Depends(get_session),
):
    """W7: Actualiza contrato Smart Split de Duplas Creativas y Modo Pausa Ética (Hiatus)."""
    if payload.author_pct + payload.partner_pct != 100:
        raise HTTPException(
            status_code=400, detail="La suma del Smart Split debe ser exactamente 100%."
        )
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")

    work.smart_split_partner_handle = payload.partner_handle
    work.smart_split_author_pct = payload.author_pct
    work.smart_split_partner_pct = payload.partner_pct
    work.hiatus_active = payload.hiatus_active
    work.hiatus_return_date = payload.hiatus_return_date
    session.add(work)
    session.commit()
    session.refresh(work)
    return {"status": "updated", "work": work}
