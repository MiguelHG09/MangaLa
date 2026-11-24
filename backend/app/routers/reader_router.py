from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from .. import finance
from ..auth import get_current_user, get_optional_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterPage,
    ChapterUnlock,
    ReadingTelemetry,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    Work,
)
from ..visibility import is_age_blocked, work_summary

router = APIRouter(
    prefix="/api/reader",
    tags=["4. Lector Inmersivo, Telemetría Proof-of-Read y Torneo (M3, M5A, M6, W3)"],
)


class TelemetryRequest(BaseModel):
    chapter_id: int = 4
    last_page_read: int = 18
    max_page_reached: int = 18
    total_pages: int = 18
    scroll_pct: float = 100.0
    active_seconds: int = 95


class VoteRequest(BaseModel):
    work_id: int = 1
    chapter_id: int = 4
    stars: float = 5.0
    review_text: str = "Excelente capítulo, el ritmo visual en Copán es impecable."
    has_spoilers: bool = False
    tip_tokens: int = 20


@router.post("/telemetry")
def record_reading_telemetry(
    payload: TelemetryRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M5A / M2: Registra progreso de lectura ('Seguir leyendo') y certifica Proof-of-Read (>=75% y >=45s)."""
    proof_ok = payload.scroll_pct >= 75.0 and payload.active_seconds >= 45
    telemetry = ReadingTelemetry(
        user_id=current_user.id,
        chapter_id=payload.chapter_id,
        last_page_read=payload.last_page_read,
        max_page_reached=payload.max_page_reached,
        total_pages=payload.total_pages,
        scroll_pct=payload.scroll_pct,
        active_seconds=payload.active_seconds,
        proof_of_read_ok=proof_ok,
    )
    session.add(telemetry)
    session.commit()
    session.refresh(telemetry)
    return {
        "proof_of_read_ok": proof_ok,
        "telemetry": telemetry,
    }


@router.post("/vote")
def cast_verified_vote(
    payload: VoteRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M6: Emite voto verificado exigiendo Capítulo Desbloqueado + Proof-of-Read en PostgreSQL."""
    chapter = session.get(Chapter, payload.chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")

    if chapter.requires_tokens:
        unlocked = session.exec(
            select(ChapterUnlock).where(
                ChapterUnlock.user_id == current_user.id,
                ChapterUnlock.chapter_id == payload.chapter_id,
            )
        ).first()
        if not unlocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Debes desbloquear el capítulo con Tokens antes de votar en el Torneo.",
            )

    telemetry = session.exec(
        select(ReadingTelemetry).where(
            ReadingTelemetry.user_id == current_user.id,
            ReadingTelemetry.chapter_id == payload.chapter_id,
            ReadingTelemetry.proof_of_read_ok == True,
        )
    ).first()
    if not telemetry:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Candado Proof-of-Read no completado: requiere >=75% de lectura y >=45s activos.",
        )

    already_voted = session.exec(
        select(TournamentVote).where(
            TournamentVote.user_id == current_user.id,
            TournamentVote.chapter_id == payload.chapter_id,
        )
    ).first()
    if already_voted:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya votaste por este capítulo.")

    if payload.tip_tokens > 0:
        # Propina (HU-23): pasa por el motor financiero → 90 % del neto al autor (o a la dupla), 10 % plataforma.
        tipped_work = session.get(Work, chapter.work_id)
        locked_user = finance.lock_user(session, current_user.id)
        tip_platform_pct = finance.config(session, "PLATFORM_TIP_FEE_PCT")
        finance.spend_tokens(
            session, locked_user, payload.tip_tokens, tx_type="AUTHOR_TIP", work=tipped_work,
            chapter_id=chapter.id, earning_source="TIP", platform_pct=tip_platform_pct,
            creator_share_pct=int(100 - tip_platform_pct),
            description=f"Propina al autor ({payload.tip_tokens} Tokens)",
        )

    work = session.get(Work, payload.work_id)
    if work:
        work.verified_votes_count += 1
        session.add(work)

    vote = TournamentVote(
        user_id=current_user.id,
        work_id=payload.work_id,
        chapter_id=payload.chapter_id,
        stars=payload.stars,
        review_text=payload.review_text,
        has_spoilers=payload.has_spoilers,
        tip_tokens=payload.tip_tokens,
    )
    session.add(vote)
    session.commit()
    return {
        "status": "vote_recorded",
        "work_verified_votes": work.verified_votes_count if work else 0,
        "new_token_balance": current_user.token_balance,
    }


@router.get("/retention/{work_id}")
def get_page_retention_funnel(
    work_id: int,
    session: Session = Depends(get_session),
):
    """W3: Consulta directamente la tabla normalizada chapter_pages (01 a 18) desde PostgreSQL."""
    chapters = session.exec(
        select(Chapter).where(Chapter.work_id == work_id).order_by(Chapter.chapter_number.desc())
    ).all()
    if not chapters:
        return {"work_id": work_id, "pages_funnel": []}

    latest_ch = chapters[0]
    pages = session.exec(
        select(ChapterPage)
        .where(ChapterPage.chapter_id == latest_ch.id)
        .order_by(ChapterPage.page_number)
    ).all()
    return {
        "work_id": work_id,
        "chapter_id": latest_ch.id,
        "chapter_number": latest_ch.chapter_number,
        "pages_funnel": pages,
    }


# ==============================================================================
# Rutas de lectura para la App Móvil (M2 Seguir leyendo, M3 Arena del Torneo)
# ==============================================================================


@router.get("/continue")
def get_continue_reading(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    M2 (HU-17): Fila "Seguir leyendo". Una entrada por obra con el último capítulo y página
    registrados por la telemetría del lector, de la más reciente a la más antigua.
    """
    rows = session.exec(
        select(ReadingTelemetry)
        .where(ReadingTelemetry.user_id == current_user.id)
        .order_by(ReadingTelemetry.updated_at.desc())
    ).all()
    seen_works = set()
    items = []
    for t in rows:
        chapter = session.get(Chapter, t.chapter_id)
        if not chapter or chapter.work_id in seen_works:
            continue
        work = session.get(Work, chapter.work_id)
        if not work or work.moderation_status != "PUBLISHED" or is_age_blocked(work, current_user):
            continue
        seen_works.add(work.id)
        items.append(
            {
                "work": work_summary(work, session),
                "chapter": {
                    "id": chapter.id,
                    "chapter_number": chapter.chapter_number,
                    "title": chapter.title,
                },
                "last_page_read": t.last_page_read,
                "total_pages": t.total_pages,
                "progress_pct": round(min(100.0, t.scroll_pct)),
                "updated_at": t.updated_at,
            }
        )
        if len(items) >= max(1, min(limit, 50)):
            break
    return items


def _tournament_phase(now: datetime) -> dict:
    """HU-07.1 DoD-1: fases del calendario mensual del torneo."""
    if now.day <= 21:
        return {"code": "CLASIFICATORIA", "label": "Fase Clasificatoria (días 1–21)"}
    if now.day <= 28:
        return {"code": "FINALISTAS", "label": "Semana de Finalistas — Top 10 (días 22–28)"}
    return {"code": "AUDITORIA", "label": "Auditoría y Anuncio de Ganadores (días 29–30)"}


@router.get("/tournament")
def get_current_tournament(
    league: Optional[str] = None,
    format: Optional[str] = None,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    M3 (HU-21): Arena del Torneo Mensual. Ediciones activas (filtrables por liga y formato)
    con su ranking por votos verificados Proof-of-Read. No hay voto directo desde aquí:
    la App lleva a "Leer para Votar".
    """
    now = datetime.utcnow()
    editions = session.exec(
        select(TournamentEdition)
        .where(TournamentEdition.status == "ACTIVE")
        .order_by(TournamentEdition.starts_at.desc())
    ).all()
    if league:
        editions = [e for e in editions if e.league == league.upper()]
    if format:
        editions = [e for e in editions if e.format in (format.upper(), "ALL")]

    result = []
    for edition in editions:
        enrollments = session.exec(
            select(TournamentEnrollment).where(
                TournamentEnrollment.tournament_id == edition.id,
                TournamentEnrollment.is_disqualified == False,  # noqa: E712
            )
        ).all()
        ranking = []
        for enrollment in enrollments:
            work = session.get(Work, enrollment.work_id)
            if not work or work.moderation_status != "PUBLISHED" or is_age_blocked(work, current_user):
                continue
            if format and work.format != format.upper():
                continue
            ranking.append(
                {
                    "work": work_summary(work, session),
                    "verified_votes": enrollment.verified_votes,
                    "verified_readers": enrollment.verified_readers,
                    "final_rank": enrollment.final_rank,
                    "is_winner": enrollment.is_winner,
                }
            )
        ranking.sort(key=lambda r: (-r["verified_votes"], -r["verified_readers"]))
        for position, row in enumerate(ranking, start=1):
            row["rank"] = position
        result.append(
            {
                "id": edition.id,
                "name": edition.name,
                "league": edition.league,
                "format": edition.format,
                "starts_at": edition.starts_at,
                "ends_at": edition.ends_at,
                "days_left": max(0, (edition.ends_at - now).days),
                "min_verified_readers": edition.min_verified_readers,
                "proof_min_scroll_pct": edition.proof_min_scroll_pct,
                "proof_min_seconds": edition.proof_min_seconds,
                "prize_description": edition.prize_description,
                "ranking": ranking,
            }
        )
    return {"phase": _tournament_phase(now), "editions": result}
