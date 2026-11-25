"""
Reglas compartidas para todos los routers del backend (Dev 1 y Dev 2).

Úsalas en lugar de repetir validaciones en cada archivo, así todos los errores se ven
igual para la App Móvil y la web:

    from ..validation import bad, clean_text, choice, naive_utc, audit, page_params

    nombre = clean_text(payload.name, "El nombre de la lista", 80)        # 400 si viene vacío o largo
    tipo = choice(payload.kind, ("PUBLICA", "PRIVADA"), "Tipo de lista")  # 400 con las opciones válidas
    if lista.owner_user_id != current_user.id:
        bad("Solo puedes editar tus propias listas.", 403)
    audit(session, current_user.id, "LIST_DELETED", f"Lista #{lista.id} eliminada.")  # bitácora SA5

Reglas de la casa (ver backend/README.md):
- Mensajes de error en español, pensados para mostrarse tal cual al usuario.
- 400 = dato inválido · 401 = sin sesión · 403 = sin permiso · 404 = no existe o no lo puede ver
  · 409 = conflicto con el estado actual (duplicado, ya resuelto) · 429 = demasiados intentos.
- Todo cambio sensible (dinero, moderación, cuentas, permisos) deja una fila en security_audit_logs.
- Fechas siempre en UTC sin zona horaria (datetime.utcnow()).
"""
from datetime import datetime, timedelta, timezone
from typing import NoReturn, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlmodel import Session, select

from .models import SecurityAuditLog


def bad(detail: str, code: int = status.HTTP_400_BAD_REQUEST) -> NoReturn:
    """Corta la petición con un error HTTP y un mensaje en español."""
    raise HTTPException(status_code=code, detail=detail)


def clean_text(value: Optional[str], field: str, max_len: int, min_len: int = 1) -> str:
    """Texto obligatorio, sin espacios sobrantes y con largo controlado."""
    clean = (value or "").strip()
    if len(clean) < min_len:
        bad(f"{field}: escribe al menos {min_len} caracteres." if min_len > 1 else f"{field} es obligatorio.")
    if len(clean) > max_len:
        bad(f"{field} admite hasta {max_len} caracteres.")
    return clean


def optional_text(value: Optional[str], field: str, max_len: int) -> str:
    """Texto opcional (puede quedar vacío) con largo controlado."""
    clean = (value or "").strip()
    if len(clean) > max_len:
        bad(f"{field} admite hasta {max_len} caracteres.")
    return clean


def choice(value: Optional[str], options: tuple, field: str) -> str:
    """Valor de una lista cerrada (sin importar mayúsculas). Responde 400 con las opciones válidas."""
    clean = (value or "").strip().upper()
    if clean not in options:
        bad(f"{field} no válido. Usa: {', '.join(options)}.")
    return clean


def int_range(value: int, field: str, low: int, high: int) -> int:
    if value is None or not low <= value <= high:
        bad(f"{field} debe estar entre {low} y {high}.")
    return value


def naive_utc(value: datetime) -> datetime:
    """Las fechas se guardan en UTC sin zona; si llegan con zona horaria se convierten."""
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def audit(session: Session, actor_user_id: Optional[int], action: str, details: str,
          target_user_id: Optional[int] = None, severity: str = "INFO") -> None:
    """Agrega una fila a la bitácora inmutable (se guarda con el commit de la petición)."""
    session.add(SecurityAuditLog(actor_user_id=actor_user_id, action=action, target_user_id=target_user_id,
                                 severity=severity, details=details))


def page_params(limit: int, offset: int, max_limit: int = 100) -> Tuple[int, int]:
    """Normaliza paginación: 1 ≤ limit ≤ max_limit y offset ≥ 0."""
    return max(1, min(int(limit or 20), max_limit)), max(0, int(offset or 0))


def check_rate(session: Session, model, user_field, user_id: int, max_count: int, window: timedelta,
               message: str, created_field=None) -> None:
    """
    Freno anti-spam por cuenta: 429 si el usuario ya hizo max_count filas de `model` en la ventana.
    Ej.: check_rate(session, PageComment, PageComment.user_id, user.id, 30, timedelta(hours=1),
                    "Comentaste demasiado seguido. Espera un momento.")
    """
    created = created_field if created_field is not None else model.created_at
    count = session.exec(
        select(func.count()).select_from(model).where(user_field == user_id, created >= datetime.utcnow() - window)
    ).one()
    if count >= max_count:
        bad(message, status.HTTP_429_TOO_MANY_REQUESTS)
