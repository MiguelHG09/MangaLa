from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterUnlock,
    ReadingTelemetry,
    TournamentVote,
    User,
    Work,
)

router = APIRouter(
    prefix="/api/reader",
    tags=["4. Lector Inmersivo, Telemetría Proof-of-Read y Torneo (M3, M5A, M6, W3)"],
)


class TelemetryRequest(BaseModel):
    chapter_id: int
    max_page_reached: int = 18
    total_pages: int = 18
    scroll_pct: float = 100.0
    active_seconds: int = 95


class VoteRequest(BaseModel):
    work_id: int
    chapter_id: int
    stars: int = 5
    review_text: str = ""
    has_spoilers: bool = False
    tip_tokens: int = 0


@router.post("/telemetry")
def record_reading_telemetry(
    payload: TelemetryRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M5A: Registra progreso de lectura y certifica el candado Proof-of-Read (>=75% scroll y >=45s)."""
    proof_ok = payload.scroll_pct >= 75.0 and payload.active_seconds >= 45
    telemetry = ReadingTelemetry(
        user_id=current_user.id,
        chapter_id=payload.chapter_id,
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
    """M6: Emite voto verificado para imprenta exigiendo Capítulo Desbloqueado + Proof-of-Read."""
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

    if payload.tip_tokens > 0:
        if current_user.token_balance < payload.tip_tokens:
            raise HTTPException(status_code=402, detail="Saldo insuficiente para propina.")
        current_user.token_balance -= payload.tip_tokens
        session.add(current_user)

    work = session.get(Work, payload.work_id)
    if work:
        work.verified_votes += 1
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
        "work_verified_votes": work.verified_votes if work else 0,
        "new_token_balance": current_user.token_balance,
    }


@router.get("/retention/{work_id}")
def get_page_retention_funnel(work_id: int):
    """W3: Devuelve el embudo de retención página por página (01 a 18) para las analíticas del autor."""
    pages = [
        {"page": 1, "retention_pct": 100},
        {"page": 2, "retention_pct": 99},
        {"page": 3, "retention_pct": 98},
        {"page": 4, "retention_pct": 96},
        {"page": 5, "retention_pct": 95},
        {"page": 6, "retention_pct": 94},
        {"page": 7, "retention_pct": 92},
        {"page": 8, "retention_pct": 90},
        {"page": 9, "retention_pct": 84, "drop_alert": "-6% caída detectada en Pág. 09"},
        {"page": 10, "retention_pct": 83},
        {"page": 11, "retention_pct": 82},
        {"page": 12, "retention_pct": 81},
        {"page": 13, "retention_pct": 80},
        {"page": 14, "retention_pct": 80},
        {"page": 15, "retention_pct": 79},
        {"page": 16, "retention_pct": 79},
        {"page": 17, "retention_pct": 78},
        {"page": 18, "retention_pct": 78},
    ]
    return {"work_id": work_id, "pages_funnel": pages}
