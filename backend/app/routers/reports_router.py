"""
Reportes de contenido de la comunidad (HU-28 → cola de moderación SA2 / HU-35).

Cualquier cuenta activa puede reportar una reseña, un comentario en página, una obra o una lista
curada. El reporte entra a la cola de SA2, donde el SuperAdmin decide si oculta el contenido o lo
mantiene (POST /api/admin/reports/{id}/resolve).

Para M7 (App Móvil) y W5 (Web Studio):
    POST /api/reports  {"target_type": "REVIEW", "target_id": 12, "reason": "SPOILER_SIN_MARCAR", "details": "..."}
    GET  /api/reports/reasons  → motivos válidos con su texto en español
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import ContentReport, CuratedList, PageComment, TournamentVote, User, Work
from ..visibility import is_author_or_admin, is_work_visible
from .admin_router import REPORT_REASON_LABELS, REPORT_TARGET_LABELS

router = APIRouter(prefix="/api/reports", tags=["6. Reportes de la comunidad (M7, W5 → SA2)"])

REPORTS_PER_DAY = 20  # Freno anti-spam por cuenta


class ReportCreateRequest(BaseModel):
    target_type: str  # REVIEW | PAGE_COMMENT | WORK | CURATED_LIST
    target_id: int
    reason: str  # SPOILER_SIN_MARCAR | ACOSO | PLAGIO | CONTENIDO_PROHIBIDO | OTRO
    details: str = ""


def _bad(detail: str, code: int = status.HTTP_400_BAD_REQUEST):
    raise HTTPException(status_code=code, detail=detail)


@router.get("/reasons")
def list_report_reasons():
    """Motivos y tipos de contenido que se pueden reportar (para armar el formulario)."""
    return {"reasons": REPORT_REASON_LABELS, "target_types": REPORT_TARGET_LABELS}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_content_report(
    payload: ReportCreateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Envía un reporte a la cola de moderación de SA2. No se puede reportar lo propio ni repetir un reporte abierto."""
    target_type = (payload.target_type or "").strip().upper()
    if target_type not in REPORT_TARGET_LABELS:
        _bad(f"Tipo de contenido no válido. Usa: {', '.join(REPORT_TARGET_LABELS)}.")
    reason = (payload.reason or "").strip().upper()
    if reason not in REPORT_REASON_LABELS:
        _bad(f"Motivo no válido. Usa: {', '.join(REPORT_REASON_LABELS)}.")
    details = (payload.details or "").strip()
    if len(details) > 500:
        _bad("El detalle admite hasta 500 caracteres.")
    if reason == "OTRO" and len(details) < 10:
        _bad("Cuéntanos brevemente qué pasa (mínimo 10 caracteres) cuando el motivo es 'Otro'.")

    not_found = "No encontramos ese contenido (puede que ya no esté disponible)."
    owner_id = None
    if target_type == "REVIEW":
        vote = session.get(TournamentVote, payload.target_id)
        if not vote or not vote.review_text or vote.is_hidden_by_admin:
            _bad(not_found, status.HTTP_404_NOT_FOUND)
        owner_id = vote.user_id
    elif target_type == "PAGE_COMMENT":
        comment = session.get(PageComment, payload.target_id)
        if not comment or comment.is_hidden_by_admin:
            _bad(not_found, status.HTTP_404_NOT_FOUND)
        owner_id = comment.user_id
    elif target_type == "WORK":
        work = session.get(Work, payload.target_id)
        if not work or not is_work_visible(work, current_user, session):
            _bad(not_found, status.HTTP_404_NOT_FOUND)
        if is_author_or_admin(work, current_user, session) and current_user.role != "SUPERADMIN":
            _bad("No puedes reportar tu propia obra.")
    else:  # CURATED_LIST
        curated = session.get(CuratedList, payload.target_id)
        if not curated or not curated.is_public:
            _bad(not_found, status.HTTP_404_NOT_FOUND)
        owner_id = curated.owner_user_id
    if owner_id == current_user.id:
        _bad("No puedes reportar tu propio contenido.")

    duplicate = session.exec(
        select(ContentReport.id).where(
            ContentReport.reporter_user_id == current_user.id,
            ContentReport.target_type == target_type,
            ContentReport.target_id == payload.target_id,
            ContentReport.status == "OPEN",
        )
    ).first()
    if duplicate:
        _bad("Ya reportaste este contenido; el equipo de MangaLa lo está revisando.", status.HTTP_409_CONFLICT)
    today_count = session.exec(
        select(func.count(ContentReport.id)).where(
            ContentReport.reporter_user_id == current_user.id,
            ContentReport.created_at >= datetime.utcnow() - timedelta(hours=24),
        )
    ).one()
    if today_count >= REPORTS_PER_DAY:
        _bad("Enviaste muchos reportes hoy. Inténtalo de nuevo mañana.", status.HTTP_429_TOO_MANY_REQUESTS)

    report = ContentReport(
        reporter_user_id=current_user.id,
        target_type=target_type,
        target_id=payload.target_id,
        reason=reason,
        details=details,
    )
    session.add(report)
    session.commit()
    session.refresh(report)
    return {"status": "received", "report_id": report.id,
            "message": "Gracias. Tu reporte llegó al equipo de moderación de MangaLa."}
