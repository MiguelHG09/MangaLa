"""
Identidad, edad y perfiles (HU-01, HU-02, HU-03, HU-04) — vistas M1 (móvil) y W2 (Web Studio).

Reglas:
- Registro nativo (sin OAuth2) con correo válido, contraseña segura, país existente y al menos 3 #Tags
  del catálogo oficial. La fecha de nacimiento es INMUTABLE (trigger en PostgreSQL) y define el candado +16.
- Login con bloqueo temporal tras 5 intentos fallidos en 15 minutos.
- Perfil Mangala: exige verificar un teléfono único por código OTP (1 teléfono = 1 cuenta) y aceptar la
  Declaración Jurada. Solo se pueden editar los campos editables; los demás se rechazan con 400.
- OTP sin proveedor de SMS: OTP_DELIVERY=demo (por defecto) devuelve el código en la respuesta para
  poder probar; OTP_DELIVERY=log solo lo escribe en el log del servidor. Para producción hay que
  conectar un proveedor real de SMS / WhatsApp.
- Contraseñas (HU-03): cambiarla con sesión (pide la actual) y recuperarla con un código de 6 dígitos.
  El código NUNCA viaja en la respuesta de la API: PASSWORD_RESET_DELIVERY=log (por defecto) lo
  escribe en el log del servidor (docker compose logs backend) hasta que haya correo o SMS. Cualquier
  cambio de contraseña cierra las sesiones abiertas antes de ese momento.
"""
import hashlib
import hmac
import os
import re
import secrets
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel, ConfigDict, EmailStr
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import finance
from ..media import delete_uploaded, read_upload, save_image
from ..auth import (
    JWT_SECRET,
    calculate_is_over_16,
    create_access_token,
    epoch_seconds,
    get_current_user,
    hash_password,
    verify_password,
)
from ..database import get_session
from ..models import (
    Category,
    Country,
    CuratedList,
    MangalaProfile,
    OfflineEncryptedDownload,
    PhoneVerification,
    SecurityAuditLog,
    Tag,
    TokenLedger,
    User,
    UserBadge,
    UserFavoriteTag,
    UserTopFavorite,
    Work,
)

router = APIRouter(
    prefix="/api/auth",
    tags=["1. Identidad: registro +16, login, OTP y perfil Mangala (M1, W2, SA1, M8, M9)"],
)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,30}$")
PEN_NAME_RE = re.compile(r"^[A-Za-z0-9_]{3,24}$")
PHONE_RE = re.compile(r"^\+50[2-7]\d{8}$")  # Centroamérica: +502 GT … +507 PA, 8 dígitos
PHONE_PREFIX = {"GT": "+502", "SV": "+503", "HN": "+504", "NI": "+505", "CR": "+506", "PA": "+507"}
CREATOR_ROLES = ("INTEGRAL", "ILUSTRADOR", "ESCRITOR")
COLLAB_STATUSES = ("ABIERTO_GUIONISTA", "ABIERTO_ILUSTRADOR", "CERRADO")
SOCIAL_KEYS = ("instagram", "tiktok", "x", "facebook", "youtube", "web")
CURRENCIES = ("HNL", "GTQ", "USD", "NIO", "CRC")
READER_THEMES = ("OLED", "SEPIA", "PAPEL")
READER_FONTS = ("SANS", "SERIF")

MIN_FAVORITE_TAGS = 3
MAX_FAVORITE_TAGS = 10
MIN_AGE = 13
PASSWORD_MIN = 8
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_MINUTES = 15
OTP_TTL_MINUTES = 10
OTP_MAX_ATTEMPTS = 5
OTP_MAX_REQUESTS = 3  # por cada 10 minutos
OTP_COOLDOWN_SECONDS = 60
OTP_VALID_FOR_ACTIVATION_HOURS = 24
OTP_DELIVERY = os.getenv("OTP_DELIVERY", "demo").strip().lower()
# HU-03: recuperar la contraseña con un código de 6 dígitos.
RESET_WINDOW_MINUTES = 15          # el código vale entre 15 y 30 minutos (ventana actual y la anterior)
RESET_REQUEST_VALID_MINUTES = 30   # solo se acepta un código si se pidió en los últimos 30 minutos
RESET_MAX_REQUESTS_PER_HOUR = 3
RESET_MAX_FAILS = 5                # por cada 15 minutos
RESET_MAX_FAILS_PER_DAY = 10
PASSWORD_RESET_DELIVERY = os.getenv("PASSWORD_RESET_DELIVERY", "log").strip().lower()


# ==============================================================================
# Modelos de entrada
# ==============================================================================
class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str = ""
    birth_date: date
    country_code: str
    favorite_tags: List[str]  # slugs del catálogo, p. ej. "#MitologíaMaya"


class LoginRequest(BaseModel):
    identifier: str  # Nombre de usuario o correo electrónico
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ForgotPasswordRequest(BaseModel):
    identifier: str  # Nombre de usuario o correo electrónico


class ResetPasswordRequest(BaseModel):
    identifier: str
    code: str
    new_password: str


class PhoneRequest(BaseModel):
    phone_e164: str


class PhoneVerifyRequest(BaseModel):
    phone_e164: str
    code: str


class ActivateMangalaRequest(BaseModel):
    pen_name: str
    display_name: str
    creator_role: str = "INTEGRAL"
    phone_e164: str
    bank_name: str
    bank_account_last4: str
    bank_currency: str = "HNL"
    bio: str = ""
    collab_status: str = "CERRADO"
    social_links: Dict[str, str] = {}
    sworn_originality: bool = False


class MangalaProfileUpdate(BaseModel):
    """Solo campos editables (HU-04 DoD-2). Cualquier otro campo se rechaza con 400 (DoD-3)."""

    model_config = ConfigDict(extra="allow")
    pen_name: Optional[str] = None
    display_name: Optional[str] = None
    creator_role: Optional[str] = None
    collab_status: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None
    social_links: Optional[Dict[str, str]] = None
    bank_name: Optional[str] = None
    bank_account_last4: Optional[str] = None
    bank_currency: Optional[str] = None
    phone_e164: Optional[str] = None  # exige un OTP verificado para el número nuevo


class UserUpdate(BaseModel):
    """Datos editables de la cuenta. birth_date, correo, usuario, rol, saldo, etc. son inmutables aquí."""

    model_config = ConfigDict(extra="allow")
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    banner_url: Optional[str] = None
    bio: Optional[str] = None
    reader_theme_pref: Optional[str] = None
    reader_font_size: Optional[int] = None
    reader_font_family: Optional[str] = None
    reader_line_height: Optional[float] = None


# ==============================================================================
# Validaciones compartidas
# ==============================================================================
def _bad(detail: str, code: int = status.HTTP_400_BAD_REQUEST):
    raise HTTPException(status_code=code, detail=detail)


def _reject_extra(payload: BaseModel, what: str) -> None:
    extra = sorted((payload.model_extra or {}).keys())
    if extra:
        _bad(f"No puedes modificar {', '.join(extra)}: no son campos editables de {what}.")


def validate_password(password: str, username: str = "") -> None:
    if len(password) < PASSWORD_MIN or len(password) > 128:
        _bad(f"La contraseña debe tener entre {PASSWORD_MIN} y 128 caracteres.")
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", password) or not re.search(r"\d", password):
        _bad("La contraseña debe combinar letras y números.")
    if username and password.lower() == username.lower():
        _bad("La contraseña no puede ser igual a tu nombre de usuario.")


MEDIA_PATH_RE = re.compile(r"^/media/[A-Za-z0-9_\-./]+\.(webp|png|jpg|jpeg)$")


def validate_media_url(value: Optional[str], field: str) -> Optional[str]:
    """
    Solo imágenes guardadas en MangaLa (/media/...). Los enlaces externos no se aceptan: no pasan por la
    limpieza de media.py (EXIF, formato, tamaño) y exponen la IP de los lectores a otros servidores.
    Para subir una imagen nueva: POST /api/auth/me/media.
    """
    if value is None or value == "":
        return None
    value = value.strip()
    if len(value) > 300 or ".." in value or not MEDIA_PATH_RE.match(value):
        _bad(f"{field}: sube la imagen con el botón de subir (POST /api/auth/me/media); no se aceptan enlaces externos.")
    return value


def _replace_media(owner, field: str, new_url: Optional[str]) -> None:
    """Cambia avatar/banner y borra el archivo anterior si lo había subido el usuario."""
    old = getattr(owner, field)
    setattr(owner, field, new_url)
    if old and old != new_url:
        delete_uploaded(old)


def validate_social(links: Dict[str, str]) -> Dict[str, str]:
    clean: Dict[str, str] = {}
    for key, value in (links or {}).items():
        key = key.strip().lower()
        if key not in SOCIAL_KEYS:
            _bad(f"Red social no soportada: {key}. Usa: {', '.join(SOCIAL_KEYS)}.")
        value = (value or "").strip()
        if not value:
            continue
        if len(value) > 100:
            _bad(f"El enlace de {key} es demasiado largo.")
        if key == "web" and not value.startswith("https://"):
            _bad("Tu página web debe empezar con https://.")
        clean[key] = value
    return clean


def normalize_phone(raw: str) -> str:
    phone = re.sub(r"[^\d+]", "", raw or "")
    if not PHONE_RE.match(phone):
        _bad("Escribe el teléfono con código de país y 8 dígitos, p. ej. +50499001122.")
    return phone


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def phone_taken(session: Session, phone: str, user_id: int) -> bool:
    """1 teléfono = 1 cuenta. Compara solo dígitos (hay teléfonos viejos guardados con espacios y guiones)."""
    target = _digits(phone)
    return any(
        _digits(p.phone_sms_verified) == target
        for p in session.exec(select(MangalaProfile).where(MangalaProfile.user_id != user_id)).all()
    )


def _otp_hash(phone: str, code: str) -> str:
    return hmac.new(JWT_SECRET.encode(), f"{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def verified_phone(session: Session, user: User, phone: str) -> Optional[PhoneVerification]:
    """OTP confirmado por ESTE usuario para ESTE número en las últimas 24 horas."""
    since = datetime.utcnow() - timedelta(hours=OTP_VALID_FOR_ACTIVATION_HOURS)
    return session.exec(
        select(PhoneVerification)
        .where(
            PhoneVerification.user_id == user.id,
            PhoneVerification.phone_e164 == phone,
            PhoneVerification.verified_at != None,  # noqa: E711
            PhoneVerification.verified_at >= since,
        )
        .order_by(PhoneVerification.id.desc())
    ).first()


def pen_name_taken(session: Session, pen_name: str, exclude_profile_id: Optional[int] = None) -> bool:
    query = select(MangalaProfile).where(func.lower(MangalaProfile.pen_name) == pen_name.lower())
    if exclude_profile_id:
        query = query.where(MangalaProfile.id != exclude_profile_id)
    return session.exec(query).first() is not None


def normalize_pen_name(raw: str) -> str:
    name = (raw or "").strip().lstrip("@")
    if not PEN_NAME_RE.match(name):
        _bad("El pseudónimo debe tener de 3 a 24 letras, números o guion bajo, sin espacios.")
    return f"@{name}"


def _audit(session: Session, action: str, user_id: Optional[int], details: str, severity: str = "INFO") -> None:
    session.add(SecurityAuditLog(actor_user_id=user_id, action=action, target_user_id=user_id,
                                 severity=severity, details=details))


# ==============================================================================
# Opciones públicas para los formularios (M1 / W2)
# ==============================================================================
@router.get("/options")
def get_registration_options(session: Session = Depends(get_session)):
    """Países, #Tags activos y reglas de validación para los formularios de registro y activación."""
    countries = session.exec(select(Country).order_by(Country.name)).all()
    tags = session.exec(select(Tag).where(Tag.is_active == True).order_by(Tag.tag_type, Tag.display_name)).all()  # noqa: E712
    # W4 (HU-13): categorías oficiales activas (las crea el SuperAdmin en SA2) para la ficha de obra.
    categories = session.exec(
        select(Category).where(Category.is_active == True).order_by(Category.sort_order, Category.name)  # noqa: E712
    ).all()
    return {
        "categories": [{"slug": c.slug, "name": c.name} for c in categories],
        "countries": [
            {"code": c.code, "name": c.name, "currency_code": c.currency_code, "phone_prefix": PHONE_PREFIX.get(c.code)}
            for c in countries
        ],
        "tags": [{"slug": t.slug, "display_name": t.display_name, "tag_type": t.tag_type} for t in tags],
        "creator_roles": list(CREATOR_ROLES),
        "collab_statuses": list(COLLAB_STATUSES),
        "social_keys": list(SOCIAL_KEYS),
        "rules": {
            "min_favorite_tags": MIN_FAVORITE_TAGS,
            "max_favorite_tags": MAX_FAVORITE_TAGS,
            "password_min_length": PASSWORD_MIN,
            "min_age": MIN_AGE,
            "plus16_age": 16,
            "username_pattern": USERNAME_RE.pattern,
            "pen_name_pattern": PEN_NAME_RE.pattern,
        },
        "otp": {"delivery": OTP_DELIVERY, "ttl_seconds": OTP_TTL_MINUTES * 60},
    }


# ==============================================================================
# HU-01 / HU-02 — Registro con candado de edad (+16)
# ==============================================================================
@router.post("/register")
def register_native(payload: RegisterRequest, session: Session = Depends(get_session)):
    """M1 / W2: registro nativo (sin OAuth2). La edad se calcula en el servidor y la fecha es inmutable."""
    username = payload.username.strip()
    email = str(payload.email).strip().lower()
    full_name = payload.full_name.strip() or username
    if not USERNAME_RE.match(username):
        _bad("El usuario debe tener de 3 a 30 letras, números o guion bajo, sin espacios.")
    validate_password(payload.password, username)
    if len(full_name) > 80:
        _bad("El nombre admite hasta 80 caracteres.")

    today = date.today()
    if payload.birth_date >= today:
        _bad("La fecha de nacimiento no puede ser hoy ni en el futuro.")
    age = today.year - payload.birth_date.year - ((today.month, today.day) < (payload.birth_date.month, payload.birth_date.day))
    if age > 120:
        _bad("Revisa tu fecha de nacimiento.")
    if age < MIN_AGE:
        _bad(f"Debes tener al menos {MIN_AGE} años para crear una cuenta en MangaLa.")

    country_code = payload.country_code.strip().upper()
    if not session.get(Country, country_code):
        _bad("País no disponible. Elige uno de Centroamérica.")

    slugs = list(dict.fromkeys(s.strip() for s in payload.favorite_tags if s and s.strip()))
    if len(slugs) < MIN_FAVORITE_TAGS:
        _bad(f"Elige al menos {MIN_FAVORITE_TAGS} géneros o #Tags favoritos.")
    if len(slugs) > MAX_FAVORITE_TAGS:
        _bad(f"Elige como máximo {MAX_FAVORITE_TAGS} #Tags.")
    tags = session.exec(select(Tag).where(Tag.slug.in_(slugs), Tag.is_active == True)).all()  # noqa: E712
    if len(tags) != len(slugs):
        unknown = sorted(set(slugs) - {t.slug for t in tags})
        _bad(f"Estos #Tags no existen en el catálogo: {', '.join(unknown)}.")

    exists = session.exec(
        select(User).where((func.lower(User.username) == username.lower()) | (func.lower(User.email) == email))
    ).first()
    if exists:
        _bad("El nombre de usuario o correo ya está registrado.", status.HTTP_409_CONFLICT)

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=full_name,
        birth_date=payload.birth_date,
        is_over_16=calculate_is_over_16(payload.birth_date),
        country_code=country_code,
        role="READER",
        status="ACTIVE",
        token_balance=0,
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        _bad("El nombre de usuario o correo ya está registrado.", status.HTTP_409_CONFLICT)

    for tag in tags:
        session.add(UserFavoriteTag(user_id=user.id, tag_id=tag.id))
    bonus = int(finance.config(session, "WELCOME_BONUS_TOKENS"))
    if bonus > 0:
        finance.add_tokens(session, user, bonus, tx_type="WELCOME_BONUS", description="Bono de bienvenida a MangaLa")
    _audit(session, "USER_REGISTERED", user.id, f"Registro nativo de @{user.username} ({user.country_code}).")
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id, user.username, user.email, user.is_over_16, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "landing_view": "M2",
        "is_over_16": user.is_over_16,
        "user": user,
    }


# ==============================================================================
# HU-03 — Login unificado (M1 / W2 / SA1)
# ==============================================================================
@router.post("/login")
def login_native(payload: LoginRequest, session: Session = Depends(get_session)):
    """
    Login nativo (sin OAuth2). SUPERADMIN → SA1; MANGALA con perfil → W3; sin perfil → W4; lectores → M2.
    Tras 5 intentos fallidos en 15 minutos la cuenta queda bloqueada temporalmente.
    """
    identifier = payload.identifier.strip()
    user = session.exec(
        select(User).where((User.username == identifier) | (func.lower(User.email) == identifier.lower()))
    ).first()

    now = datetime.utcnow()
    if user:
        last_ok = session.exec(
            select(func.max(SecurityAuditLog.created_at)).where(
                SecurityAuditLog.target_user_id == user.id, SecurityAuditLog.action == "LOGIN_OK")
        ).one()
        since = max(now - timedelta(minutes=LOGIN_LOCK_MINUTES), last_ok or datetime.min)
        fails = session.exec(
            select(func.count(SecurityAuditLog.id)).where(
                SecurityAuditLog.target_user_id == user.id,
                SecurityAuditLog.action == "LOGIN_FAILED",
                SecurityAuditLog.created_at > since,
            )
        ).one()
        if fails >= LOGIN_MAX_FAILS:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Demasiados intentos fallidos. Espera {LOGIN_LOCK_MINUTES} minutos e inténtalo de nuevo.",
            )

    if not user or not verify_password(payload.password, user.password_hash):
        session.add(SecurityAuditLog(
            action="LOGIN_FAILED", target_user_id=user.id if user else None, severity="WARN",
            details=f"Intento fallido de inicio de sesión para '{identifier[:60]}'.",
        ))
        session.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos.")

    if user.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"La cuenta @{user.username} se encuentra en estado {user.status}.",
        )

    user.last_login_at = now
    session.add(user)
    _audit(session, "LOGIN_OK", user.id, f"Inicio de sesión exitoso de @{user.username} con rol {user.role}.")
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id, user.username, user.email, user.is_over_16, user.role)
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    landing_view = "SA1" if user.role == "SUPERADMIN" else ("W3" if profile else "W4")
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "landing_view": landing_view,
        "user": user,
        "mangala_profile": profile,
        # HU-03: con contraseña temporal (SA5) la App y la web piden cambiarla antes de seguir.
        "must_change_password": user.must_change_password,
    }


# ==============================================================================
# Contraseñas (HU-03): cambiar con sesión y recuperar con código
# ==============================================================================
def _find_user(session: Session, identifier: str) -> Optional[User]:
    identifier = (identifier or "").strip()
    if not identifier:
        return None
    return session.exec(
        select(User).where((User.username == identifier) | (func.lower(User.email) == identifier.lower()))
    ).first()


def _recent_events(session: Session, user_id: int, action: str, minutes: int) -> int:
    since = datetime.utcnow() - timedelta(minutes=minutes)
    return session.exec(
        select(func.count(SecurityAuditLog.id)).where(
            SecurityAuditLog.target_user_id == user_id,
            SecurityAuditLog.action == action,
            SecurityAuditLog.created_at > since,
        )
    ).one()


def set_new_password(user: User, new_password: str, must_change: bool = False) -> None:
    """Guarda la contraseña (bcrypt) y cierra las sesiones abiertas antes de este momento."""
    user.password_hash = hash_password(new_password)
    user.password_changed_at = datetime.utcnow()
    user.must_change_password = must_change


def _reset_window(moment: datetime) -> int:
    return epoch_seconds(moment) // (RESET_WINDOW_MINUTES * 60)


def _reset_code(user: User, window: int) -> str:
    """
    Código de 6 dígitos firmado con JWT_SECRET. Depende de la contraseña actual (deja de servir en cuanto
    la cuenta cambia de contraseña) y de la ventana de tiempo (vence solo). No se guarda en la base.
    """
    digest = hmac.new(JWT_SECRET.encode(), f"reset:{user.id}:{user.password_hash}:{window}".encode(),
                      hashlib.sha256).digest()
    return f"{int.from_bytes(digest[:8], 'big') % 1_000_000:06d}"


def _deliver_reset_code(user: User, code: str) -> None:
    if PASSWORD_RESET_DELIVERY == "log":
        print(f"[MangaLa] Código para restablecer la contraseña de @{user.username}: {code} "
              f"(vence en {RESET_WINDOW_MINUTES} minutos)", flush=True)
    # Antes del lanzamiento: enviar por correo o SMS aquí (PASSWORD_RESET_DELIVERY=email / sms).


@router.post("/me/password")
def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    HU-03 (W2P, M8): cambia la contraseña con sesión iniciada. Pide la contraseña actual (o la temporal
    que dio el SuperAdmin), cierra las sesiones de los demás dispositivos y devuelve un token nuevo
    para seguir conectado en este. 5 intentos fallidos bloquean el cambio 15 minutos.
    """
    if _recent_events(session, current_user.id, "PASSWORD_CHANGE_FAILED", LOGIN_LOCK_MINUTES) >= LOGIN_MAX_FAILS:
        _bad(f"Demasiados intentos fallidos. Espera {LOGIN_LOCK_MINUTES} minutos e inténtalo de nuevo.",
             status.HTTP_429_TOO_MANY_REQUESTS)
    if not verify_password(payload.current_password or "", current_user.password_hash):
        _audit(session, "PASSWORD_CHANGE_FAILED", current_user.id,
               f"@{current_user.username} escribió mal su contraseña actual al intentar cambiarla.", "WARN")
        session.commit()
        _bad("La contraseña actual no es correcta.")
    validate_password(payload.new_password, current_user.username)
    if verify_password(payload.new_password, current_user.password_hash):
        _bad("La contraseña nueva debe ser distinta a la actual.")

    set_new_password(current_user, payload.new_password)
    session.add(current_user)
    _audit(session, "PASSWORD_CHANGED", current_user.id,
           f"@{current_user.username} cambió su contraseña; se cerraron sus otras sesiones.")
    session.commit()
    session.refresh(current_user)
    token = create_access_token(current_user.id, current_user.username, current_user.email,
                                current_user.is_over_16, current_user.role)
    return {"status": "password_changed", "access_token": token, "token_type": "bearer", "user": current_user}


@router.post("/password/forgot")
def request_password_reset(payload: ForgotPasswordRequest, session: Session = Depends(get_session)):
    """
    HU-03 (W2, M1): pide un código de 6 dígitos para restablecer la contraseña. La respuesta es la misma
    exista o no la cuenta (no revela quién está registrado) y nunca incluye el código.
    Máximo 3 pedidos por hora por cuenta.
    """
    generic = {
        "status": "requested",
        "detail": f"Si la cuenta existe, te enviamos un código de 6 dígitos. Vence en {RESET_WINDOW_MINUTES} minutos.",
        "ttl_minutes": RESET_WINDOW_MINUTES,
    }
    user = _find_user(session, payload.identifier)
    if not user or user.status != "ACTIVE":
        return generic
    if _recent_events(session, user.id, "PASSWORD_RESET_REQUESTED", 60) >= RESET_MAX_REQUESTS_PER_HOUR:
        return generic
    code = _reset_code(user, _reset_window(datetime.utcnow()))
    _audit(session, "PASSWORD_RESET_REQUESTED", user.id,
           f"Se pidió un código para restablecer la contraseña de @{user.username}.")
    session.commit()
    _deliver_reset_code(user, code)
    return generic


@router.post("/password/reset")
def reset_password_with_code(payload: ResetPasswordRequest, session: Session = Depends(get_session)):
    """
    HU-03 (W2, M1): restablece la contraseña con el código. El código solo vale si se pidió en los últimos
    30 minutos; 5 intentos fallidos en 15 minutos (o 10 en un día) bloquean la recuperación de esa cuenta.
    Al terminar se cierran todas las sesiones y hay que iniciar sesión con la contraseña nueva.
    """
    invalid = "Código incorrecto o vencido. Pide uno nuevo si ya pasaron 15 minutos."
    user = _find_user(session, payload.identifier)
    if not user or user.status != "ACTIVE":
        _bad(invalid)
    if (_recent_events(session, user.id, "PASSWORD_RESET_FAILED", LOGIN_LOCK_MINUTES) >= RESET_MAX_FAILS
            or _recent_events(session, user.id, "PASSWORD_RESET_FAILED", 24 * 60) >= RESET_MAX_FAILS_PER_DAY):
        _bad("Demasiados intentos con códigos incorrectos. Espera un rato o pide ayuda al equipo de MangaLa.",
             status.HTTP_429_TOO_MANY_REQUESTS)

    code = re.sub(r"\D", "", payload.code or "")
    window = _reset_window(datetime.utcnow())
    requested = _recent_events(session, user.id, "PASSWORD_RESET_REQUESTED", RESET_REQUEST_VALID_MINUTES) > 0
    valid = requested and len(code) == 6 and any(
        hmac.compare_digest(code, _reset_code(user, w)) for w in (window, window - 1)
    )
    if not valid:
        _audit(session, "PASSWORD_RESET_FAILED", user.id,
               f"Código de recuperación incorrecto o vencido para @{user.username}.", "WARN")
        session.commit()
        _bad(invalid)

    validate_password(payload.new_password, user.username)
    set_new_password(user, payload.new_password)
    session.add(user)
    _audit(session, "PASSWORD_RESET", user.id,
           f"@{user.username} restableció su contraseña con código; se cerraron todas sus sesiones.")
    session.commit()
    return {"status": "password_reset", "detail": "Listo: ya puedes iniciar sesión con tu contraseña nueva."}


@router.get("/me")
def get_me_full_normalized(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Todos los datos normalizados (3FN) del usuario actual."""
    country = session.get(Country, current_user.country_code)
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
    fav_tag_links = session.exec(select(UserFavoriteTag).where(UserFavoriteTag.user_id == current_user.id)).all()
    fav_tags = [session.get(Tag, link.tag_id) for link in fav_tag_links]
    top_fav_links = session.exec(
        select(UserTopFavorite).where(UserTopFavorite.user_id == current_user.id).order_by(UserTopFavorite.rank_slot)
    ).all()
    top_4_works = [{"rank_slot": item.rank_slot, "work": session.get(Work, item.work_id)} for item in top_fav_links]
    return {
        "user": current_user,
        "country": country,
        "mangala_profile": profile,
        "favorite_tags": [t.slug for t in fav_tags if t],
        "passport_top_4_works": top_4_works,
        "badges": session.exec(select(UserBadge).where(UserBadge.user_id == current_user.id)).all(),
        "curated_lists": session.exec(select(CuratedList).where(CuratedList.owner_user_id == current_user.id)).all(),
        "offline_encrypted_downloads": session.exec(
            select(OfflineEncryptedDownload).where(OfflineEncryptedDownload.user_id == current_user.id)
        ).all(),
        "token_ledger_history": session.exec(
            select(TokenLedger).where(TokenLedger.user_id == current_user.id).order_by(TokenLedger.id.desc())
        ).all(),
    }


@router.patch("/me")
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Edita nombre, avatar, banner, biografía y preferencias del lector. La fecha de nacimiento es inmutable."""
    _reject_extra(payload, "tu cuenta (la fecha de nacimiento, el correo, el usuario y el saldo son inmutables)")
    data = payload.model_dump(exclude_unset=True)
    if "full_name" in data:
        name = (data["full_name"] or "").strip()
        if not 1 <= len(name) <= 80:
            _bad("El nombre debe tener entre 1 y 80 caracteres.")
        current_user.full_name = name
    for field in ("avatar_url", "banner_url"):
        if field in data:
            _replace_media(current_user, field, validate_media_url(data[field], field))
    if "bio" in data:
        bio = (data["bio"] or "").strip()
        if len(bio) > 280:
            _bad("La biografía admite hasta 280 caracteres.")
        current_user.bio = bio
    if "reader_theme_pref" in data:
        if data["reader_theme_pref"] not in READER_THEMES:
            _bad(f"Tema inválido ({', '.join(READER_THEMES)}).")
        current_user.reader_theme_pref = data["reader_theme_pref"]
    if "reader_font_size" in data:
        if data["reader_font_size"] is None or not 14 <= data["reader_font_size"] <= 24:
            _bad("El tamaño de letra va de 14 a 24.")
        current_user.reader_font_size = data["reader_font_size"]
    if "reader_font_family" in data:
        if data["reader_font_family"] not in READER_FONTS:
            _bad(f"Tipografía inválida ({', '.join(READER_FONTS)}).")
        current_user.reader_font_family = data["reader_font_family"]
    if "reader_line_height" in data:
        if data["reader_line_height"] is None or not 1.2 <= data["reader_line_height"] <= 2.0:
            _bad("El interlineado va de 1.2 a 2.0.")
        current_user.reader_line_height = data["reader_line_height"]
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return {"status": "updated", "user": current_user}


@router.post("/me/media")
async def upload_my_media(
    file: UploadFile = File(...),
    kind: str = Form("avatar"),
    target: str = Form("account"),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    HU-04 / M8: sube tu avatar o banner (JPG, PNG o WebP; avatar hasta 5 MB, banner hasta 8 MB).
    target=account → perfil de lector (M8) · target=mangala → perfil público de autor (W2P / M9).
    La imagen se limpia y se guarda como WebP (media.py); la anterior se borra.
    """
    kind = (kind or "").strip().lower()
    if kind not in ("avatar", "banner"):
        _bad("Tipo de imagen no válido: usa avatar o banner.")
    target = (target or "").strip().lower()
    if target not in ("account", "mangala"):
        _bad("Destino no válido: usa account (lector) o mangala (autor).")
    owner = current_user
    if target == "mangala":
        owner = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
        if not owner:
            _bad("Primero activa tu perfil Mangala en el Web Studio.", status.HTTP_404_NOT_FOUND)

    raw = await read_upload(file, kind)
    saved = save_image(raw, kind)
    _replace_media(owner, f"{kind}_url", saved.url)
    session.add(owner)
    session.commit()
    session.refresh(owner)
    key = "user" if target == "account" else "mangala_profile"
    return {"status": "uploaded", "url": saved.url, "width": saved.width, "height": saved.height, key: owner}


# ==============================================================================
# HU-04 — Verificación del teléfono por código OTP
# ==============================================================================
@router.post("/phone/request-otp")
def request_phone_otp(
    payload: PhoneRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Envía un código de 6 dígitos (válido 10 min). Máximo 3 códigos cada 10 minutos y 1 por minuto."""
    phone = normalize_phone(payload.phone_e164)
    if phone_taken(session, phone, current_user.id):
        _bad("Ese teléfono ya está registrado en otra cuenta (1 teléfono = 1 cuenta).", status.HTTP_409_CONFLICT)
    now = datetime.utcnow()
    recent = session.exec(
        select(PhoneVerification)
        .where(PhoneVerification.user_id == current_user.id,
               PhoneVerification.created_at >= now - timedelta(minutes=OTP_TTL_MINUTES))
        .order_by(PhoneVerification.id.desc())
    ).all()
    if recent and (now - recent[0].created_at).total_seconds() < OTP_COOLDOWN_SECONDS:
        wait = int(OTP_COOLDOWN_SECONDS - (now - recent[0].created_at).total_seconds()) + 1
        _bad(f"Espera {wait} segundos antes de pedir otro código.", status.HTTP_429_TOO_MANY_REQUESTS)
    if len(recent) >= OTP_MAX_REQUESTS:
        _bad("Pediste demasiados códigos. Inténtalo en 10 minutos.", status.HTTP_429_TOO_MANY_REQUESTS)

    code = f"{secrets.randbelow(1_000_000):06d}"
    session.add(PhoneVerification(
        user_id=current_user.id, phone_e164=phone, code_hash=_otp_hash(phone, code), attempts=0,
        expires_at=now + timedelta(minutes=OTP_TTL_MINUTES),
    ))
    _audit(session, "OTP_REQUESTED", current_user.id, f"Código OTP enviado a ****{phone[-4:]}.")
    session.commit()

    response = {"status": "sent", "phone_e164": phone, "expires_in_seconds": OTP_TTL_MINUTES * 60,
                "delivery": OTP_DELIVERY}
    if OTP_DELIVERY == "log":
        print(f"[MangaLa][OTP] Código para {phone}: {code}", flush=True)
    else:
        # Sin proveedor de SMS: modo de prueba, el código viaja en la respuesta.
        response["demo_code"] = code
    return response


@router.post("/phone/verify")
def verify_phone_otp(
    payload: PhoneVerifyRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Confirma el código. 5 intentos por código; después hay que pedir uno nuevo."""
    phone = normalize_phone(payload.phone_e164)
    code = (payload.code or "").strip()
    if not re.fullmatch(r"\d{6}", code):
        _bad("El código tiene 6 dígitos.")
    otp = session.exec(
        select(PhoneVerification)
        .where(PhoneVerification.user_id == current_user.id, PhoneVerification.phone_e164 == phone,
               PhoneVerification.verified_at == None)  # noqa: E711
        .order_by(PhoneVerification.id.desc())
        .with_for_update()
    ).first()
    now = datetime.utcnow()
    if not otp or otp.expires_at < now:
        _bad("El código venció o no existe. Pide uno nuevo.")
    if otp.attempts >= OTP_MAX_ATTEMPTS:
        _bad("Demasiados intentos con este código. Pide uno nuevo.", status.HTTP_429_TOO_MANY_REQUESTS)
    otp.attempts += 1
    session.add(otp)
    if not hmac.compare_digest(otp.code_hash, _otp_hash(phone, code)):
        session.commit()
        left = OTP_MAX_ATTEMPTS - otp.attempts
        _bad(f"Código incorrecto. Te quedan {left} intento(s)." if left else "Código incorrecto. Pide uno nuevo.")
    otp.verified_at = now
    _audit(session, "OTP_VERIFIED", current_user.id, f"Teléfono ****{phone[-4:]} verificado.")
    session.commit()
    return {"status": "verified", "phone_e164": phone, "verified_at": otp.verified_at}


# ==============================================================================
# HU-04 — Activación y edición del perfil Mangala (W2)
# ==============================================================================
def _validate_bank(name: Optional[str], last4: Optional[str], currency: Optional[str]) -> None:
    if name is not None and not 3 <= len(name.strip()) <= 80:
        _bad("Escribe el nombre del banco o billetera (3 a 80 caracteres).")
    if last4 is not None and not re.fullmatch(r"\d{4}", last4.strip()):
        _bad("Escribe los últimos 4 dígitos de tu cuenta. MangaLa solo guarda la cuenta enmascarada.")
    if currency is not None and currency.upper() not in CURRENCIES:
        _bad(f"Moneda inválida ({', '.join(CURRENCIES)}).")


@router.post("/activate-mangala")
def activate_mangala_profile(
    payload: ActivateMangalaRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W2 (HU-04): crea el perfil de creador. Exige OTP verificado y Declaración Jurada. Queda en KYC PENDING."""
    if not payload.sworn_originality:
        _bad("Debes aceptar la Declaración Jurada de Obra 100% Original.")
    if session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first():
        _bad("Tu perfil Mangala ya existe. Edítalo desde tu perfil.", status.HTTP_409_CONFLICT)

    pen_name = normalize_pen_name(payload.pen_name)
    if pen_name_taken(session, pen_name):
        _bad("Ese pseudónimo ya está en uso.", status.HTTP_409_CONFLICT)
    display_name = payload.display_name.strip()
    if not 3 <= len(display_name) <= 80:
        _bad("Escribe tu nombre de autor (3 a 80 caracteres).")
    if payload.creator_role not in CREATOR_ROLES:
        _bad(f"Rol creativo inválido ({', '.join(CREATOR_ROLES)}).")
    if payload.collab_status not in COLLAB_STATUSES:
        _bad(f"Estado de dupla inválido ({', '.join(COLLAB_STATUSES)}).")
    if len(payload.bio.strip()) > 280:
        _bad("La biografía admite hasta 280 caracteres.")
    _validate_bank(payload.bank_name, payload.bank_account_last4, payload.bank_currency)
    links = validate_social(payload.social_links)

    phone = normalize_phone(payload.phone_e164)
    otp = verified_phone(session, current_user, phone)
    if not otp:
        _bad("Primero verifica tu teléfono con el código OTP.", status.HTTP_403_FORBIDDEN)
    if phone_taken(session, phone, current_user.id):
        _bad("Ese teléfono ya está registrado en otra cuenta (1 teléfono = 1 cuenta).", status.HTTP_409_CONFLICT)

    profile = MangalaProfile(
        user_id=current_user.id,
        pen_name=pen_name,
        display_name=display_name,
        creator_role=payload.creator_role,
        bio=payload.bio.strip() or "Creador original en MangaLa.",
        phone_sms_verified=phone,
        phone_verified_at=otp.verified_at,
        bank_name=payload.bank_name.strip(),
        bank_account_masked=f"****-{payload.bank_account_last4.strip()}",
        bank_currency=payload.bank_currency.upper(),
        sworn_originality=True,
        verification_status="PENDING",
        collab_status=payload.collab_status,
        open_to_collab=payload.collab_status != "CERRADO",
        social_links=links,
    )
    session.add(profile)
    if current_user.role == "READER":
        current_user.role = "MANGALA"
        session.add(current_user)
    _audit(session, "MANGALA_ACTIVATED", current_user.id,
           f"@{current_user.username} activó su perfil {pen_name} (KYC pendiente de revisión).")
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        _bad("Ese pseudónimo o teléfono ya está registrado en otra cuenta.", status.HTTP_409_CONFLICT)
    session.refresh(profile)
    return {"status": "ok", "mangala_profile": profile}


@router.patch("/mangala-profile")
def update_mangala_profile(
    payload: MangalaProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W2 (HU-04 DoD-2 y DoD-3): edita los campos editables del autor. Cambiar la cuenta bancaria de un perfil
    verificado lo devuelve a KYC PENDING (protege los retiros). Cambiar el teléfono exige un OTP nuevo.
    """
    _reject_extra(payload, "tu perfil (verificación, saldos y estadísticas los gestiona MangaLa)")
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
    if not profile:
        _bad("Activa primero tu perfil Mangala.", status.HTTP_404_NOT_FOUND)
    data = payload.model_dump(exclude_unset=True)

    if data.get("pen_name") is not None:
        pen_name = normalize_pen_name(data["pen_name"])
        if pen_name.lower() != profile.pen_name.lower() and pen_name_taken(session, pen_name, profile.id):
            _bad("Ese pseudónimo ya está en uso.", status.HTTP_409_CONFLICT)
        profile.pen_name = pen_name
    if data.get("display_name") is not None:
        name = data["display_name"].strip()
        if not 3 <= len(name) <= 80:
            _bad("Escribe tu nombre de autor (3 a 80 caracteres).")
        profile.display_name = name
    if data.get("creator_role") is not None:
        if data["creator_role"] not in CREATOR_ROLES:
            _bad(f"Rol creativo inválido ({', '.join(CREATOR_ROLES)}).")
        profile.creator_role = data["creator_role"]
    if data.get("collab_status") is not None:
        if data["collab_status"] not in COLLAB_STATUSES:
            _bad(f"Estado de dupla inválido ({', '.join(COLLAB_STATUSES)}).")
        profile.collab_status = data["collab_status"]
        profile.open_to_collab = data["collab_status"] != "CERRADO"
    if "bio" in data:
        bio = (data["bio"] or "").strip()
        if len(bio) > 280:
            _bad("La biografía admite hasta 280 caracteres.")
        profile.bio = bio
    for field in ("avatar_url", "banner_url"):
        if field in data:
            _replace_media(profile, field, validate_media_url(data[field], field))
    if data.get("social_links") is not None:
        profile.social_links = validate_social(data["social_links"])

    bank_changed = kyc_reset = False
    _validate_bank(data.get("bank_name"), data.get("bank_account_last4"), data.get("bank_currency"))
    if data.get("bank_name") is not None and data["bank_name"].strip() != profile.bank_name:
        profile.bank_name, bank_changed = data["bank_name"].strip(), True
    if data.get("bank_account_last4") is not None:
        masked = f"****-{data['bank_account_last4'].strip()}"
        if masked != profile.bank_account_masked:
            profile.bank_account_masked, bank_changed = masked, True
    if data.get("bank_currency") is not None and data["bank_currency"].upper() != profile.bank_currency:
        profile.bank_currency, bank_changed = data["bank_currency"].upper(), True
    if bank_changed and profile.verification_status in ("VERIFIED", "REJECTED"):
        previous_kyc = profile.verification_status
        profile.verification_status = "PENDING"
        kyc_reset = True
        _audit(session, "BANK_DETAILS_CHANGED", current_user.id,
               f"{profile.pen_name} cambió su cuenta de cobro: KYC {previous_kyc} vuelve a revisión antes del próximo retiro.",
               "WARN")

    if data.get("phone_e164") is not None:
        phone = normalize_phone(data["phone_e164"])
        if _digits(phone) != _digits(profile.phone_sms_verified):
            otp = verified_phone(session, current_user, phone)
            if not otp:
                _bad("Verifica el número nuevo con el código OTP antes de guardarlo.", status.HTTP_403_FORBIDDEN)
            if phone_taken(session, phone, current_user.id):
                _bad("Ese teléfono ya está registrado en otra cuenta (1 teléfono = 1 cuenta).", status.HTTP_409_CONFLICT)
            profile.phone_sms_verified = phone
            profile.phone_verified_at = otp.verified_at
            if profile.verification_status == "REJECTED":
                # Corrigió su teléfono después de un rechazo: el SuperAdmin vuelve a revisar su KYC (SA5).
                profile.verification_status = "PENDING"
                kyc_reset = True
            _audit(session, "PHONE_CHANGED", current_user.id, f"{profile.pen_name} cambió su teléfono a ****{phone[-4:]}.")

    session.add(profile)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        _bad("Ese pseudónimo o teléfono ya está registrado en otra cuenta.", status.HTTP_409_CONFLICT)
    session.refresh(profile)
    return {"status": "updated", "mangala_profile": profile, "kyc_reset": kyc_reset}
