from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import finance
from ..auth import get_current_user, get_optional_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterPage,
    ChapterUnlock,
    MangalaProfile,
    PlatformPricingConfig,
    ReadingTelemetry,
    SmartSplitContract,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    UserBadge,
    Work,
)
from ..validation import bad, int_range, optional_text
from ..visibility import (
    STAR_STEPS,
    is_age_blocked,
    is_author_or_admin,
    is_chapter_free,
    is_work_visible,
    work_summary,
)

router = APIRouter(
    prefix="/api/reader",
    tags=["4. Lector Inmersivo, Telemetría Proof-of-Read y Torneo (M3, M5A, M6, W3)"],
)

# Proof-of-Read (regla de negocio inquebrantable): >= 75 % recorrido y >= 45 s activos.
PROOF_MIN_SCROLL_PCT = 75.0
PROOF_MIN_SECONDS = 45
MAX_ACTIVE_SECONDS = 24 * 3600
MAX_REVIEW_CHARS = 2000
MAX_TIP_TOKENS = 1000


def _vote_config(session: Session, key: str, fallback: float) -> float:
    row = session.exec(select(PlatformPricingConfig).where(PlatformPricingConfig.config_key == key)).first()
    return float(row.numeric_value) if row is not None else fallback


class TelemetryRequest(BaseModel):
    chapter_id: int
    last_page_read: int = 1
    max_page_reached: int = 1
    total_pages: int = 1
    scroll_pct: float = 0.0
    active_seconds: int = 0


class VoteRequest(BaseModel):
    work_id: int
    chapter_id: int
    stars: float
    review_text: str = ""
    has_spoilers: bool = False
    tip_tokens: int = 0
    device_fingerprint: Optional[str] = None


def _is_work_collaborator(session: Session, work: Work, user: User) -> bool:
    """True si el usuario es el autor o co-autor (Smart Split) de la obra: no puede votarla."""
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    if not profile:
        return False
    if profile.id == work.author_profile_id:
        return True
    contract = session.exec(select(SmartSplitContract).where(SmartSplitContract.work_id == work.id)).first()
    return bool(contract and profile.id in (contract.primary_author_id, contract.collaborator_author_id))


@router.post("/telemetry")
def record_reading_telemetry(
    payload: TelemetryRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    M5A / M2: Registra progreso de lectura ('Seguir leyendo') y certifica Proof-of-Read (>=75% y >=45s).

    Una sola fila por lector y capítulo: cada llamada la actualiza (el progreso máximo y el tiempo
    activo nunca bajan, y una vez certificada la lectura queda certificada). Solo se acepta para
    capítulos que el lector puede abrir: obra visible, sin candado +16 y capítulo gratis o desbloqueado.
    """
    chapter = session.get(Chapter, payload.chapter_id)
    work = session.get(Work, chapter.work_id) if chapter else None
    if not chapter or not work or not is_work_visible(work, current_user, session) or is_age_blocked(work, current_user):
        bad("Capítulo no encontrado.", status.HTTP_404_NOT_FOUND)

    total_pages = int_range(payload.total_pages, "El total de páginas", 1, 5000)
    last_page = int_range(payload.last_page_read, "La última página leída", 1, total_pages)
    max_page = int_range(payload.max_page_reached, "La página máxima alcanzada", last_page, total_pages)
    if not 0.0 <= payload.scroll_pct <= 100.0:
        bad("El recorrido debe estar entre 0 y 100 %.")
    seconds = int_range(payload.active_seconds, "Los segundos activos", 0, MAX_ACTIVE_SECONDS)

    if not is_chapter_free(chapter) and not is_author_or_admin(work, current_user, session):
        unlocked = session.exec(
            select(ChapterUnlock).where(
                ChapterUnlock.user_id == current_user.id, ChapterUnlock.chapter_id == chapter.id
            )
        ).first()
        if not unlocked:
            bad("Desbloquea el capítulo con Tokens para leerlo.", status.HTTP_403_FORBIDDEN)

    telemetry = session.exec(
        select(ReadingTelemetry)
        .where(ReadingTelemetry.user_id == current_user.id, ReadingTelemetry.chapter_id == chapter.id)
        .order_by(ReadingTelemetry.updated_at.desc())
        .with_for_update()
    ).first()
    if telemetry is None:
        telemetry = ReadingTelemetry(user_id=current_user.id, chapter_id=chapter.id)
    telemetry.last_page_read = last_page
    telemetry.max_page_reached = max(telemetry.max_page_reached or 1, max_page)
    telemetry.total_pages = total_pages
    telemetry.scroll_pct = max(telemetry.scroll_pct or 0.0, payload.scroll_pct)
    telemetry.active_seconds = max(telemetry.active_seconds or 0, seconds)
    telemetry.proof_of_read_ok = telemetry.proof_of_read_ok or (
        telemetry.scroll_pct >= PROOF_MIN_SCROLL_PCT and telemetry.active_seconds >= PROOF_MIN_SECONDS
    )
    telemetry.updated_at = datetime.utcnow()
    session.add(telemetry)
    session.commit()
    session.refresh(telemetry)
    return {
        "proof_of_read_ok": telemetry.proof_of_read_ok,
        "telemetry": telemetry,
    }


@router.post("/vote")
def cast_verified_vote(
    payload: VoteRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    M6: Emite voto verificado exigiendo Capítulo Desbloqueado + Proof-of-Read en PostgreSQL.

    El capítulo manda: `work_id` debe ser el de ese capítulo, la obra debe estar publicada y
    visible para el lector (candado +16) y el autor o co-autor no puede votar su propia obra.
    Antifraude (HU-23): cupo mensual de votos (10 base + 3 con Pase MangaLa), 1 voto por obra
    por edición de torneo, huella de dispositivo e IP, e insignia Cazatalentos (<100 votos).
    """
    stars = payload.stars
    if stars not in STAR_STEPS:
        bad("La calificación debe ir de 0.5 a 5.0 estrellas en pasos de 0.5.")
    review_text = optional_text(payload.review_text, "La reseña", MAX_REVIEW_CHARS)
    tip_tokens = int_range(payload.tip_tokens, "La propina", 0, MAX_TIP_TOKENS)

    chapter = session.get(Chapter, payload.chapter_id)
    work = session.get(Work, chapter.work_id) if chapter else None
    if not chapter or not work or work.moderation_status != "PUBLISHED" or is_age_blocked(work, current_user):
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")
    if payload.work_id != chapter.work_id:
        bad("El capítulo no pertenece a esa obra.")
    if _is_work_collaborator(session, work, current_user):
        bad("No puedes votar tu propia obra.", status.HTTP_403_FORBIDDEN)

    if not is_chapter_free(chapter):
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

    # Control de cupo mensual de votos (HU-23): 10 base + 3 adicionales con Pase MangaLa.
    finance.refresh_subscriptions(session, current_user)
    base_votes = int(_vote_config(session, "VOTES_PER_MONTH", 10.0))
    extra_votes = int(_vote_config(session, "PASS_EXTRA_VOTES", 3.0)) if current_user.has_mangala_pass else 0
    monthly_limit = base_votes + extra_votes
    now = datetime.utcnow()
    month_start = datetime(now.year, now.month, 1)
    used_votes = session.exec(
        select(func.count(TournamentVote.id)).where(
            TournamentVote.user_id == current_user.id,
            TournamentVote.created_at >= month_start,
        )
    ).one()
    if used_votes >= monthly_limit:
        bad(
            f"Has alcanzado el límite mensual de votos ({monthly_limit}). El cupo se renueva el primer día del próximo mes.",
            status.HTTP_403_FORBIDDEN,
        )

    # Vinculación al Torneo activo (HU-21 / HU-23): si la obra compite, máximo 1 voto por torneo.
    active_enrollment = session.exec(
        select(TournamentEnrollment)
        .join(TournamentEdition, TournamentEnrollment.tournament_id == TournamentEdition.id)
        .where(
            TournamentEnrollment.work_id == work.id,
            TournamentEdition.status == "ACTIVE",
            TournamentEnrollment.is_disqualified == False,  # noqa: E712
        )
    ).first()

    if active_enrollment:
        already_voted_tournament = session.exec(
            select(TournamentVote).where(
                TournamentVote.user_id == current_user.id,
                TournamentVote.work_id == work.id,
                TournamentVote.tournament_id == active_enrollment.tournament_id,
            )
        ).first()
        if already_voted_tournament:
            bad("Ya emitiste tu voto para esta obra en la edición actual del Torneo.", status.HTTP_409_CONFLICT)

    if tip_tokens > 0:
        # Propina (HU-23): pasa por el motor financiero → 90 % del neto al autor (o a la dupla), 10 % plataforma.
        locked_user = finance.lock_user(session, current_user.id)
        tip_platform_pct = finance.config(session, "PLATFORM_TIP_FEE_PCT")
        finance.spend_tokens(
            session, locked_user, tip_tokens, tx_type="AUTHOR_TIP", work=work,
            chapter_id=chapter.id, earning_source="TIP", platform_pct=tip_platform_pct,
            creator_share_pct=int(100 - tip_platform_pct),
            description=f"Propina al autor ({tip_tokens} Tokens)",
        )

    # Contador con bloqueo de fila: dos votos simultáneos no se pisan.
    locked_work = session.exec(select(Work).where(Work.id == work.id).with_for_update()).one()
    locked_work.verified_votes_count += 1
    session.add(locked_work)

    tournament_id = None
    if active_enrollment:
        tournament_id = active_enrollment.tournament_id
        locked_enrollment = session.exec(
            select(TournamentEnrollment)
            .where(TournamentEnrollment.id == active_enrollment.id)
            .with_for_update()
        ).one()
        locked_enrollment.verified_votes += 1
        locked_enrollment.verified_readers += 1
        session.add(locked_enrollment)

    # Antifraude (IP y Huella de dispositivo) + Medalla Cazatalentos Temprano (HU-23)
    client_ip = None
    if request:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            client_ip = forwarded.split(",")[0].strip()
        elif request.client:
            client_ip = request.client.host

    views_at_vote = locked_work.verified_votes_count
    if active_enrollment and views_at_vote < 100:
        existing_badge = session.exec(
            select(UserBadge).where(
                UserBadge.user_id == current_user.id,
                UserBadge.badge_code == "CAZATALENTOS",
            )
        ).first()
        if not existing_badge:
            session.add(
                UserBadge(
                    user_id=current_user.id,
                    badge_code="CAZATALENTOS",
                    badge_title="Cazatalentos Temprano",
                    badge_description="Votó por una obra cuando tenía menos de 100 votos verificados.",
                    awarded_at=now,
                )
            )

    vote = TournamentVote(
        user_id=current_user.id,
        work_id=work.id,
        chapter_id=chapter.id,
        tournament_id=tournament_id,
        stars=stars,
        review_text=review_text,
        has_spoilers=payload.has_spoilers,
        tip_tokens=tip_tokens,
        device_fingerprint=payload.device_fingerprint,
        ip_address=client_ip,
        views_at_vote=views_at_vote,
        created_at=now,
    )
    session.add(vote)
    try:
        session.commit()
    except IntegrityError:
        # Voto simultáneo duplicado: la base lo rechaza y se deshace también la propina.
        session.rollback()
        bad("Ya votaste por este capítulo o por esta obra en el torneo actual.", status.HTTP_409_CONFLICT)
    session.refresh(current_user)
    return {
        "status": "vote_recorded",
        "work_verified_votes": locked_work.verified_votes_count,
        "new_token_balance": current_user.token_balance,
        "monthly_votes_remaining": max(0, monthly_limit - (used_votes + 1)),
        "tournament_id": tournament_id,
    }


@router.get("/retention/{work_id}")
def get_page_retention_funnel(
    work_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """W3: Consulta directamente la tabla normalizada chapter_pages (01 a 18) desde PostgreSQL."""
    work = session.get(Work, work_id)
    if not work or not is_work_visible(work, current_user, session) or is_age_blocked(work, current_user):
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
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

    user_vote_status = None
    if current_user:
        finance.refresh_subscriptions(session, current_user)
        base_votes = int(_vote_config(session, "VOTES_PER_MONTH", 10.0))
        extra_votes = int(_vote_config(session, "PASS_EXTRA_VOTES", 3.0)) if current_user.has_mangala_pass else 0
        limit = base_votes + extra_votes
        month_start = datetime(now.year, now.month, 1)
        used = session.exec(
            select(func.count(TournamentVote.id)).where(
                TournamentVote.user_id == current_user.id,
                TournamentVote.created_at >= month_start,
            )
        ).one()
        user_vote_status = {
            "monthly_limit": limit,
            "monthly_used": used,
            "monthly_remaining": max(0, limit - used),
            "has_pass": current_user.has_mangala_pass,
        }

    response_data = {"phase": _tournament_phase(now), "editions": result}
    if user_vote_status is not None:
        response_data["user_vote_status"] = user_vote_status
    return response_data
