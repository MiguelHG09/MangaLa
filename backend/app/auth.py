import calendar
import os
from datetime import date, datetime, timedelta
from typing import Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session, select

from .database import get_session
from .models import User

# Clave para firmar los JWT. Es OBLIGATORIA y debe venir del entorno (.env), nunca del código:
# con una clave conocida cualquiera podría fabricar un token de SUPERADMIN.
# Genera una con:  python -c "import secrets; print(secrets.token_urlsafe(48))"
_CLAVES_INSEGURAS = {"", "balam_jade_ancestral_secret_key_hn_2026", "cambia_esto"}
JWT_SECRET = os.getenv("JWT_SECRET", "")
if JWT_SECRET in _CLAVES_INSEGURAS or len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET no está definido o es inseguro. Defínelo en .env con al menos 32 caracteres "
        "aleatorios (python -c \"import secrets; print(secrets.token_urlsafe(48))\")."
    )
JWT_ALGORITHM = "HS256"
security = HTTPBearer(auto_error=False)

# HU-03: con una contraseña temporal (puesta por el SuperAdmin en SA5) solo se puede ver el perfil y
# cambiarla. Cualquier otra ruta responde 403 hasta que el usuario elija su propia contraseña.
MUST_CHANGE_ALLOWED_PATHS = {"/api/auth/me", "/api/auth/me/password"}


def epoch_seconds(moment: datetime) -> int:
    """Segundos UTC de un datetime sin zona horaria (así se guardan en la base)."""
    return calendar.timegm(moment.utctimetuple())


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"), hashed_password.encode("utf-8")
    )


def calculate_is_over_16(birth_date: date) -> bool:
    today = date.today()
    age = (
        today.year
        - birth_date.year
        - ((today.month, today.day) < (birth_date.month, birth_date.day))
    )
    return age >= 16


def create_access_token(
    user_id: int,
    username: str,
    email: str,
    is_over_16: bool,
    role: str = "READER",
) -> str:
    now = datetime.utcnow()
    payload = {
        "sub": str(user_id),
        "username": username,
        "email": email,
        "is_over_16": is_over_16,
        "role": role,
        # iat: cuándo se emitió; si la contraseña cambia después, el token deja de valer (HU-03).
        "iat": epoch_seconds(now),
        "exp": now + timedelta(days=7),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _user_from_token(
    credentials: Optional[HTTPAuthorizationCredentials],
    session: Session,
    path: Optional[str] = None,
    enforce_password_change: bool = True,
) -> User:
    # Sin token no hay sesión: nunca se "presta" la identidad de otra cuenta.
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inicia sesión para continuar (token de autenticación requerido).",
        )
    try:
        payload = jwt.decode(
            credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM]
        )
        user_id = int(payload.get("sub", 0))
        issued_at = int(payload.get("iat") or 0)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token JWT inválido o expirado.",
        )

    user = session.get(User, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )
    if user.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"La cuenta @{user.username} se encuentra en estado {user.status}.",
        )
    # HU-03: un cambio de contraseña cierra las sesiones abiertas antes de ese momento.
    if user.password_changed_at and issued_at < epoch_seconds(user.password_changed_at):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tu contraseña cambió. Inicia sesión de nuevo.",
        )
    if enforce_password_change and user.must_change_password and path not in MUST_CHANGE_ALLOWED_PATHS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Debes cambiar tu contraseña temporal antes de continuar.",
        )
    return user


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    session: Session = Depends(get_session),
) -> User:
    return _user_from_token(credentials, session, request.url.path)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    session: Session = Depends(get_session),
) -> Optional[User]:
    """
    Para rutas públicas que personalizan la respuesta si hay sesión (candado +16, desbloqueos).
    Sin token, o con un token vencido o inválido, se responde como visitante anónimo en lugar
    de fallar: así un JWT viejo guardado en el navegador no rompe el catálogo público.
    """
    if not credentials:
        return None
    try:
        return _user_from_token(credentials, session, enforce_password_change=False)
    except HTTPException:
        return None


def get_current_superadmin(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    session: Session = Depends(get_session),
) -> User:
    # Exige un JWT válido de una cuenta con rol SUPERADMIN; no hay cuenta "de respaldo".
    user = _user_from_token(credentials, session, request.url.path)
    if user.role != "SUPERADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol SUPERADMIN para ejecutar esta operación.",
        )
    return user
