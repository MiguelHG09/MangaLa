from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterPage,
    ChapterUnlock,
    ReadingTelemetry,
    TokenLedger,
    TournamentVote,
    User,
    Work,
)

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

    if payload.tip_tokens > 0:
        if current_user.token_balance < payload.tip_tokens:
            raise HTTPException(status_code=402, detail="Saldo insuficiente para propina.")
        current_user.token_balance -= payload.tip_tokens
        session.add(current_user)
        session.add(
            TokenLedger(
                user_id=current_user.id,
                tx_type="AUTHOR_TIP",
                tokens_delta=-payload.tip_tokens,
                balance_after=current_user.token_balance,
                related_work_id=payload.work_id,
                related_chapter_id=payload.chapter_id,
                creator_net_share_pct=90,
                description=f"Propina al autor ({payload.tip_tokens} Tokens)",
            )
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
