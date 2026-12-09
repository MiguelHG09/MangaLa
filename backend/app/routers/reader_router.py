from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import finance, torneo
from ..auth import get_current_user, get_optional_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterPage,
    ChapterUnlock,
    MangalaProfile,
    PhoneVerification,
    ReadingTelemetry,
    SmartSplitContract,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    Work,
)
from ..validation import bad, int_range, optional_text
from ..visibility import (
    NOVEL_MIN_WORDS,
    STAR_STEPS,
    is_age_blocked,
    is_author_or_admin,
    is_chapter_free,
    is_chapter_released,
    is_work_visible,
    novel_word_count,
    released_chapters_clause,
    work_summary,
)

# W3 (HU-25): lectores mínimos del capítulo para calcular el embudo con la telemetría real,
# y caída (en puntos) entre dos páginas seguidas que se marca como alerta.
MIN_TELEMETRY_READERS = 10
DROP_ALERT_POINTS = 10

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
MAX_FINGERPRINT_CHARS = 200
# Antifraude (HU-23, DoD-2): ráfagas desde una misma IP y cuentas recién creadas quedan en cuarentena (SA3).
BURST_WINDOW_MINUTES = 10
BURST_MAX_VOTES_SAME_IP = 4   # el 5.º voto por la misma obra desde la misma IP en 10 minutos queda en revisión
NEW_ACCOUNT_HOURS = 24


def _monthly_vote_quota(session: Session, user: User, now: datetime) -> tuple:
    """
    Cupo mensual de votos (HU-23): VOTES_PER_MONTH + PASS_EXTRA_VOTES si tiene Pase MangaLa (ambos en SA4).
    Devuelve (límite, usados en el mes). El mes se cuenta en UTC, igual que el calendario del torneo.
    """
    finance.refresh_subscriptions(session, user)
    limit = int(finance.config(session, "VOTES_PER_MONTH"))
    if user.has_mangala_pass:
        limit += int(finance.config(session, "PASS_EXTRA_VOTES"))
    month_start = datetime(now.year, now.month, 1)
    used = session.exec(
        select(func.count(TournamentVote.id)).where(
            TournamentVote.user_id == user.id,
            TournamentVote.created_at >= month_start,
        )
    ).one()
    return limit, used


def _has_verified_phone(session: Session, user: User) -> bool:
    if session.exec(select(PhoneVerification.id).where(
            PhoneVerification.user_id == user.id, PhoneVerification.verified_at != None)).first():  # noqa: E711
        return True
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    return bool(profile and profile.phone_verified_at)


def _quarantine_reason(session: Session, user: User, work: Work, ip: Optional[str], now: datetime) -> Optional[str]:
    """
    HU-23 (DoD-2): devuelve por qué el voto debe esperar revisión en SA3, o None si cuenta de inmediato.
    - Ráfaga: ya hay 4 votos por esta obra desde la misma IP en los últimos 10 minutos.
    - Cuenta nueva: creada hace menos de 24 horas y sin teléfono verificado.
    """
    if ip:
        recientes = session.exec(
            select(func.count(TournamentVote.id)).where(
                TournamentVote.work_id == work.id,
                TournamentVote.ip_address == ip,
                TournamentVote.created_at >= now - timedelta(minutes=BURST_WINDOW_MINUTES),
            )
        ).one()
        if recientes >= BURST_MAX_VOTES_SAME_IP:
            return f"Ráfaga: {recientes + 1} votos por esta obra desde la misma IP en {BURST_WINDOW_MINUTES} minutos."
    if user.created_at > now - timedelta(hours=NEW_ACCOUNT_HOURS) and not _has_verified_phone(session, user):
        return f"Cuenta nueva (menos de {NEW_ACCOUNT_HOURS} horas) sin teléfono verificado."
    return None


def _client_ip(request: Request) -> Optional[str]:
    """
    IP real del lector (antifraude HU-23). En producción todo entra por el Worker de Cloudflare, que
    escribe X-Real-IP con la IP que vio Cloudflare (CF-Connecting-IP): el celular no la puede falsificar.
    X-Forwarded-For NO se usa: su primer valor lo puede escribir el propio cliente.
    """
    ip = (request.headers.get("x-real-ip") or request.headers.get("cf-connecting-ip") or "").strip()
    if not ip and request.client:
        ip = request.client.host or ""
    return ip[:45] or None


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
    if not is_chapter_released(chapter) and not is_author_or_admin(work, current_user, session):
        bad("Capítulo no encontrado.", status.HTTP_404_NOT_FOUND)  # borrador o estreno programado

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
            bad("Desbloquea el capítulo con Plumas para leerlo.", status.HTTP_403_FORBIDDEN)

    telemetry = session.exec(
        select(ReadingTelemetry)
        .where(ReadingTelemetry.user_id == current_user.id, ReadingTelemetry.chapter_id == chapter.id)
        .order_by(ReadingTelemetry.updated_at.desc())
        .with_for_update()
    ).first()
    if telemetry is None:
        telemetry = ReadingTelemetry(user_id=current_user.id, chapter_id=chapter.id)
    was_certified = bool(telemetry.proof_of_read_ok)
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
    if telemetry.proof_of_read_ok and not was_certified:
        # Primer capítulo certificado de este lector en esta obra: cuenta como una lectura verificada
        # (works.verified_readers_count: "lecturas" en M7, Joyas Ocultas y la insignia Cazatalentos).
        otro_certificado = session.exec(
            select(ReadingTelemetry.id)
            .join(Chapter, Chapter.id == ReadingTelemetry.chapter_id)
            .where(
                ReadingTelemetry.user_id == current_user.id,
                Chapter.work_id == work.id,
                ReadingTelemetry.chapter_id != chapter.id,
                ReadingTelemetry.proof_of_read_ok == True,  # noqa: E712
            )
        ).first()
        if not otro_certificado:
            locked_work = session.exec(select(Work).where(Work.id == work.id).with_for_update()).one()
            locked_work.verified_readers_count += 1
            session.add(locked_work)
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
    Antifraude (HU-23): cupo mensual de votos, 1 voto por obra por edición de torneo, 1 voto por obra al mes
    por dispositivo (huella), y cuarentena (no cuenta hasta que SA3 lo acepte) para ráfagas desde una misma IP
    y cuentas de menos de 24 horas sin teléfono verificado.
    """
    stars = payload.stars
    if stars not in STAR_STEPS:
        bad("La calificación debe ir de 0.5 a 5.0 estrellas en pasos de 0.5.")
    review_text = optional_text(payload.review_text, "La reseña", MAX_REVIEW_CHARS)
    tip_tokens = int_range(payload.tip_tokens, "La propina", 0, MAX_TIP_TOKENS)
    fingerprint = optional_text(payload.device_fingerprint, "La huella del dispositivo", MAX_FINGERPRINT_CHARS) or None

    chapter = session.get(Chapter, payload.chapter_id)
    work = session.get(Work, chapter.work_id) if chapter else None
    if not chapter or not work or work.moderation_status != "PUBLISHED" or is_age_blocked(work, current_user):
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")
    if not is_chapter_released(chapter):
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
                detail="Debes desbloquear el capítulo con Plumas antes de votar en el Torneo.",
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
    # HU-03.3 DoD-2: un capítulo de novela cuenta para el torneo desde 800 palabras.
    if work.format == "NOVELA_LIGERA" and novel_word_count(chapter.novel_content_md) < NOVEL_MIN_WORDS:
        bad(f"Este capítulo tiene menos de {NOVEL_MIN_WORDS} palabras: no cuenta para el torneo. Vota por otro capítulo de la obra.")

    # Control de cupo mensual de votos (HU-23). La fila del lector queda bloqueada hasta el commit:
    # dos votos simultáneos no pueden pasarse del cupo ni gastar dos veces el mismo saldo de la propina.
    locked_user = finance.lock_user(session, current_user.id)
    now = datetime.utcnow()
    monthly_limit, used_votes = _monthly_vote_quota(session, locked_user, now)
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

    # Antifraude (HU-23, DoD-2): máximo 1 voto por obra al mes desde un mismo dispositivo, aunque cambie la cuenta.
    client_ip = _client_ip(request)
    if fingerprint:
        same_device = session.exec(
            select(TournamentVote.id).where(
                TournamentVote.work_id == work.id,
                TournamentVote.device_fingerprint == fingerprint,
                TournamentVote.user_id != current_user.id,
                TournamentVote.created_at >= datetime(now.year, now.month, 1),
            )
        ).first()
        if same_device:
            bad("Desde este dispositivo ya se votó por esta obra este mes.", status.HTTP_409_CONFLICT)
    quarantine_reason = _quarantine_reason(session, locked_user, work, client_ip, now)

    if tip_tokens > 0:
        # Propina (HU-23): pasa por el motor financiero → 90 % del neto al autor (o a la dupla), 10 % plataforma.
        tip_platform_pct = finance.config(session, "PLATFORM_TIP_FEE_PCT")
        finance.spend_tokens(
            session, locked_user, tip_tokens, tx_type="AUTHOR_TIP", work=work,
            chapter_id=chapter.id, earning_source="TIP", platform_pct=tip_platform_pct,
            creator_share_pct=int(100 - tip_platform_pct),
            description=f"Propina al autor ({tip_tokens} Plumas)",
        )

    # Contador con bloqueo de fila: dos votos simultáneos no se pisan. Un voto en cuarentena no suma
    # (ni a la obra ni al torneo) hasta que el SuperAdmin lo acepte en SA3 (HU-36).
    locked_work = session.exec(select(Work).where(Work.id == work.id).with_for_update()).one()
    tournament_id = active_enrollment.tournament_id if active_enrollment else None
    if not quarantine_reason:
        locked_work.verified_votes_count += 1
        session.add(locked_work)
        if active_enrollment:
            locked_enrollment = session.exec(
                select(TournamentEnrollment)
                .where(TournamentEnrollment.id == active_enrollment.id)
                .with_for_update()
            ).one()
            torneo.sumar_voto(locked_enrollment, stars)
            session.add(locked_enrollment)
            session.flush()
            torneo.actualizar_puntaje(session, session.get(TournamentEdition, active_enrollment.tournament_id),
                                      locked_enrollment)

    # views_at_vote = lecturas verificadas de la obra en este momento; la insignia Cazatalentos se entrega al
    # cierre del torneo (app/torneo.py) si la obra queda en el Top 3 y tenía menos de 100 lecturas (HU-07.2, DoD-4).
    views_at_vote = locked_work.verified_readers_count

    vote = TournamentVote(
        user_id=current_user.id,
        work_id=work.id,
        chapter_id=chapter.id,
        tournament_id=tournament_id,
        stars=stars,
        review_text=review_text,
        has_spoilers=payload.has_spoilers,
        tip_tokens=tip_tokens,
        device_fingerprint=fingerprint,
        ip_address=client_ip,
        views_at_vote=views_at_vote,
        is_quarantined=bool(quarantine_reason),
        quarantine_reason=quarantine_reason,
        created_at=now,
    )
    session.add(vote)
    try:
        session.commit()
    except IntegrityError:
        # Voto simultáneo duplicado: la base lo rechaza y se deshace también la propina.
        session.rollback()
        bad("Ya votaste por este capítulo o por esta obra en el torneo actual.", status.HTTP_409_CONFLICT)
    session.refresh(locked_user)
    return {
        "status": "vote_quarantined" if quarantine_reason else "vote_recorded",
        "detail": (
            "Tu voto quedó en revisión antifraude: contará en cuanto el equipo de MangaLa lo apruebe."
            if quarantine_reason else "Voto verificado registrado."
        ),
        "work_verified_votes": locked_work.verified_votes_count,
        "new_token_balance": locked_user.token_balance,
        "monthly_votes_remaining": max(0, monthly_limit - (used_votes + 1)),
        "tournament_id": tournament_id,
    }


@router.get("/retention/{work_id}")
def get_page_retention_funnel(
    work_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    session: Session = Depends(get_session),
):
    """
    W3: Embudo de retención página por página del último capítulo (tabla chapter_pages).
    Es un dato del autor (y la base del Radar Editorial): solo lo ven el autor, el co-autor del
    Smart Split y el SuperAdmin. A cualquier otro se le responde 404, como si la obra no existiera.
    """
    work = session.get(Work, work_id)
    if not work or current_user is None or not (
        current_user.role == "SUPERADMIN" or _is_work_collaborator(session, work, current_user)
    ):
        bad("Obra no encontrada.", status.HTTP_404_NOT_FOUND)
    chapters = session.exec(
        select(Chapter).where(Chapter.work_id == work_id, released_chapters_clause())
        .order_by(Chapter.chapter_number.desc())
    ).all()
    if not chapters:
        return {"work_id": work_id, "pages_funnel": []}

    latest_ch = chapters[0]
    pages = session.exec(
        select(ChapterPage)
        .where(ChapterPage.chapter_id == latest_ch.id)
        .order_by(ChapterPage.page_number)
    ).all()
    # HU-25: con suficientes lectores, el embudo sale de la telemetría real (reading_telemetry.max_page_reached):
    # % de lectores del capítulo que llegaron a cada página. Con pocos lectores se muestra lo guardado en
    # chapter_pages (semilla o 100 % en capítulos nuevos) y la respuesta lo indica en "source".
    reached = session.exec(
        select(ReadingTelemetry.max_page_reached).where(ReadingTelemetry.chapter_id == latest_ch.id)
    ).all()
    readers = len(reached)
    funnel = [p.model_dump() for p in pages]
    source = "stored"
    if readers >= MIN_TELEMETRY_READERS and funnel:
        source = "telemetry"
        previous = 100.0
        for row in funnel:
            pct = round(100.0 * sum(1 for m in reached if m >= row["page_number"]) / readers, 1)
            drop = previous - pct
            row["retention_pct"] = pct
            row["drop_alert_note"] = (
                f"Aquí deja de leer el {drop:.0f}% de los lectores del capítulo." if drop >= DROP_ALERT_POINTS else None
            )
            previous = pct
    return {
        "work_id": work_id,
        "chapter_id": latest_ch.id,
        "chapter_number": latest_ch.chapter_number,
        "readers_count": readers,
        "min_readers_for_telemetry": MIN_TELEMETRY_READERS,
        "source": source,
        "pages_funnel": funnel,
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
    con su ranking por el puntaje oficial (40/35/15/10). No hay voto directo desde aquí:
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
                    "final_score": round(enrollment.final_score, 1),
                    "final_rank": enrollment.final_rank,
                    "is_winner": enrollment.is_winner,
                }
            )
        # HU-21: orden por el puntaje oficial (40/35/15/10, tarea "puntajes_torneo"); empates, por votos.
        ranking.sort(key=lambda r: (-r["final_score"], -r["verified_votes"], -r["verified_readers"]))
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
        limit, used = _monthly_vote_quota(session, current_user, now)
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
