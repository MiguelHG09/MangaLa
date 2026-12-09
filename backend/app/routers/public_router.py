"""
Datos públicos para la landing W1 (HU-10 · HU-01.1, HU-01.2, HU-01.3). Sin sesión y de solo lectura.

- GET /api/public/tournament/top   → Top 5 por liga del Torneo Mensual con cuenta regresiva.
- GET /api/public/presales         → Preventas físicas abiertas en Balam Escrow (copias en vivo).
- GET /api/public/works/{id}/preview → Primeras 3 páginas o párrafos gratis para el modal de vista previa.
- GET /api/public/mangalas/{id}      → Perfil público del autor (M9): obras publicadas, tienda y cifras.

Reglas:
- Solo obras PUBLICADAS; nunca datos privados del autor (teléfono, banco, saldos).
- Obras +16: aparecen en el ranking con la portada marcada, pero su vista previa NO se muestra
  a visitantes anónimos (hay que abrirla en la App con una cuenta +16).
- Respuestas con caché corta (Cache-Control) para que la landing cargue rápido.
"""
import re
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlmodel import Session, select

from .. import finance
from ..auth import get_optional_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterPage,
    MangalaProfile,
    MerchItem,
    PresaleCampaign,
    TournamentEdition,
    TournamentEnrollment,
    User,
    Work,
)
from ..visibility import is_age_blocked, public_profile, rating_summary, released_chapters_clause
from .reader_router import _tournament_phase

router = APIRouter(prefix="/api/public", tags=["0. Público · Landing W1 (sin sesión)"])

PREVIEW_PAGES = 3
PREVIEW_PARAGRAPHS = 3
PUBLIC_SITE = "https://mangala.miguelhg09.workers.dev"


def _cache(response: Response, seconds: int) -> None:
    response.headers["Cache-Control"] = f"public, max-age={seconds}"


def _author(session: Session, work: Work) -> dict:
    profile = session.get(MangalaProfile, work.author_profile_id)
    user = session.get(User, profile.user_id) if profile else None
    return {
        "pen_name": profile.pen_name if profile else None,
        "display_name": profile.display_name if profile else None,
        "country_code": user.country_code if user else None,
    }


def _work_card(session: Session, work: Work) -> dict:
    return {
        "id": work.id,
        "title": work.title,
        "slug": work.slug,
        "cover_url": work.cover_url or None,
        "format": work.format,
        "age_rating": work.age_rating,
        "is_plus16": work.age_rating == "PLUS_16",
        "author": _author(session, work),
    }


@router.get("/tournament/top")
def tournament_top(
    response: Response,
    limit: int = Query(default=5, ge=1, le=10),
    session: Session = Depends(get_session),
):
    """
    HU-01.2: Top por liga de las ediciones activas, ordenado por el puntaje oficial
    (40 % votos verificados · 35 % retención · 15 % calificación · 10 % editorial).
    Incluye server_time y ends_at para una cuenta regresiva sincronizada con el servidor.
    """
    now = datetime.utcnow()
    editions = session.exec(
        select(TournamentEdition).where(TournamentEdition.status == "ACTIVE").order_by(TournamentEdition.league)
    ).all()
    leagues: List[dict] = []
    for edition in editions:
        enrollments = session.exec(
            select(TournamentEnrollment).where(
                TournamentEnrollment.tournament_id == edition.id,
                TournamentEnrollment.is_disqualified == False,  # noqa: E712
            )
        ).all()
        rows = []
        for enrollment in enrollments:
            work = session.get(Work, enrollment.work_id)
            if not work or work.moderation_status != "PUBLISHED":
                continue
            rows.append(
                {
                    "work": _work_card(session, work),
                    "final_score": round(enrollment.final_score, 1),
                    "verified_votes": enrollment.verified_votes,
                    "verified_readers": enrollment.verified_readers,
                    "rating_avg": round(enrollment.rating_avg, 2) if enrollment.rating_avg else None,
                    "retention_rate": round(enrollment.retention_rate, 1),
                }
            )
        rows.sort(key=lambda r: (-r["final_score"], -r["verified_votes"], -r["verified_readers"]))
        for position, row in enumerate(rows, start=1):
            row["rank"] = position
        leagues.append(
            {
                "tournament_id": edition.id,
                "name": edition.name,
                "league": edition.league,
                "format": edition.format,
                "ends_at": edition.ends_at,
                "prize_description": edition.prize_description,
                "total_works": len(rows),
                "top": rows[:limit],
            }
        )
    _cache(response, 60)
    return {"server_time": now, "phase": _tournament_phase(now), "leagues": leagues}


@router.get("/presales")
def open_presales(response: Response, session: Session = Depends(get_session)):
    """HU-01.2 / HU-07: preventas físicas abiertas (meta de copias y avance en vivo) y las ya enviadas a imprenta."""
    now = datetime.utcnow()
    campaigns = session.exec(
        select(PresaleCampaign).where(PresaleCampaign.escrow_status.in_(["COLLECTING_IN_ESCROW", "IN_PRINTING"]))
    ).all()
    result = []
    for campaign in campaigns:
        if campaign.escrow_status == "COLLECTING_IN_ESCROW" and campaign.closes_at and campaign.closes_at <= now:
            continue
        work = session.get(Work, campaign.work_id)
        if not work or work.moderation_status != "PUBLISHED":
            continue
        goal = max(campaign.goal_copies, 1)
        result.append(
            {
                "id": campaign.id,
                "work": _work_card(session, work),
                "edition_title": campaign.edition_title,
                "reserved_copies": campaign.reserved_copies,
                "goal_copies": campaign.goal_copies,
                "progress_pct": min(100, round(campaign.reserved_copies * 100 / goal)),
                "unit_price_usd": campaign.unit_price_usd,
                "escrow_status": campaign.escrow_status,
                "closes_at": campaign.closes_at,
            }
        )
    result.sort(key=lambda c: (c["escrow_status"] != "COLLECTING_IN_ESCROW", -c["progress_pct"]))
    _cache(response, 60)
    return {"server_time": now, "presales": result, "hnl_rate": finance.hnl_rate(session)}


def _paragraphs(markdown: str, count: int) -> List[str]:
    blocks = [b.strip() for b in re.split(r"\n\s*\n", markdown or "") if b.strip()]
    texto = [b for b in blocks if not b.startswith("#") and not b.startswith("![")]  # sin subtítulos ni ilustraciones
    return texto[:count]


@router.get("/works/{work_id}/preview")
def work_preview(work_id: int, response: Response, session: Session = Depends(get_session)):
    """
    HU-01.2 DoD-3: vista previa gratis (primeras 3 páginas o 3 párrafos del capítulo 1) y enlaces
    para seguir leyendo y votar en la App. Las obras +16 no muestran contenido a visitantes anónimos.
    """
    work = session.get(Work, work_id)
    if not work or work.moderation_status != "PUBLISHED":
        raise HTTPException(status_code=404, detail="Obra no encontrada.")
    first: Optional[Chapter] = session.exec(
        select(Chapter)
        .where(Chapter.work_id == work.id, released_chapters_clause())
        .order_by(Chapter.chapter_number)
    ).first()

    preview = {
        "work": {**_work_card(session, work), "synopsis": work.synopsis, "publication_status": work.publication_status},
        "age_gate": work.age_rating == "PLUS_16",
        "chapter": None,
        "pages": [],
        "paragraphs": [],
        "app_deep_link": f"mangala://work/{work.id}",
        "download_url": f"{PUBLIC_SITE}/?descargar=1&obra={work.id}",
    }
    if first and not preview["age_gate"]:
        preview["chapter"] = {"id": first.id, "number": first.chapter_number, "title": first.title}
        if work.format == "NOVELA_LIGERA":
            preview["paragraphs"] = _paragraphs(first.novel_content_md, PREVIEW_PARAGRAPHS)
        else:
            pages = session.exec(
                select(ChapterPage).where(ChapterPage.chapter_id == first.id)
                .order_by(ChapterPage.page_number).limit(PREVIEW_PAGES)
            ).all()
            preview["pages"] = [
                {"number": p.page_number, "url": p.image_webp_url, "width": p.width_px, "height": p.height_px}
                for p in pages
            ]
    _cache(response, 300)
    return preview


# ---------------------------------------------------------------------------
# M9 · Perfil público del Mangala (HU-02.2 de la matriz MoSCoW · HU-32 del tablero)
# ---------------------------------------------------------------------------
SOCIAL_KEYS = ("instagram", "tiktok", "x", "facebook", "youtube", "web")


@router.get("/mangalas/{profile_id}")
def mangala_public_profile(
    profile_id: int,
    response: Response,
    user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M9: lo que cualquiera puede ver de un autor. Nunca teléfono, banco ni saldos (public_profile).
    - Solo obras PUBLICADAS; las +16 se ocultan a cuentas menores de 16 años (candado de edad).
    - Cifras que el autor no puede editar (HU-02.2 DoD-3): lecturas verificadas, calificación de los lectores y
      torneos ganados.
    - Tienda: el merch activo de sus obras.
    Autor inexistente, suspendido o borrado → 404.
    """
    profile = session.get(MangalaProfile, profile_id)
    owner = session.get(User, profile.user_id) if profile else None
    if not profile or not owner or owner.status != "ACTIVE":
        raise HTTPException(status_code=404, detail="No encontramos a este autor.")

    works = session.exec(
        select(Work)
        .where(Work.author_profile_id == profile.id, Work.moderation_status == "PUBLISHED")
        .order_by(Work.id)
    ).all()
    works = [w for w in works if not is_age_blocked(w, user)]
    cards, total_stars, total_votes = [], 0.0, 0
    for work in works:
        rating = rating_summary(session, work.id)
        if rating["count"]:
            total_stars += rating["average"] * rating["count"]
            total_votes += rating["count"]
        cards.append({
            "id": work.id,
            "title": work.title,
            "slug": work.slug,
            "cover_url": work.cover_url or None,
            "format": work.format,
            "age_rating": work.age_rating,
            "is_tournament_winner": work.is_tournament_winner,
            "verified_readers_count": work.verified_readers_count,
            "rating_average": rating["average"],
            "rating_count": rating["count"],
        })

    titles = {w.id: w.title for w in works}
    merch = session.exec(
        select(MerchItem).where(MerchItem.work_id.in_(list(titles) or [0]), MerchItem.is_active == True)  # noqa: E712
        .order_by(MerchItem.id)
    ).all()
    social = {k: str(v)[:200] for k, v in (profile.social_links or {}).items() if k in SOCIAL_KEYS and v}

    # Con sesión la respuesta depende de la edad del lector: que ningún caché compartido la guarde.
    response.headers["Cache-Control"] = "private, max-age=30"
    return {
        "profile": {
            **public_profile(profile),
            "collab_status": profile.collab_status,
            "avatar_url": profile.avatar_url or owner.avatar_url,
            "banner_url": profile.banner_url or owner.banner_url,
            "social_links": social,
            "country_code": owner.country_code,
            "member_since": profile.created_at.date().isoformat(),
        },
        "stats": {
            "published_works": len(works),
            "verified_reads": sum(w.verified_readers_count for w in works),
            "tournament_wins": sum(1 for w in works if w.is_tournament_winner),
            "rating_average": round(total_stars / total_votes, 1) if total_votes else None,
            "rating_count": total_votes,
        },
        "works": cards,
        "merch": [
            {"id": m.id, "work_id": m.work_id, "work_title": titles.get(m.work_id), "name": m.name,
             "item_type": m.item_type, "price_usd": m.price_usd, "stock_available": m.stock_available}
            for m in merch
        ],
    }
