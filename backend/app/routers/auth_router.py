from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, or_, select

from ..auth import (
    calculate_is_over_16,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from ..database import get_session
from ..models import (
    Country,
    CuratedList,
    MangalaProfile,
    OfflineEncryptedDownload,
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
    tags=["1. Autenticación Nativa, Usuario 'prueba', SuperAdmin 'admin' y Perfiles (M1, W2, SA1, M8, M9)"],
)


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: str = "Lector MangaLa"
    birth_date: date
    country_code: str = "HN"
    favorite_tags: List[str] = ["#MitologíaMaya", "#Nahual", "#Acción"]


class LoginRequest(BaseModel):
    identifier: str = "prueba"  # Acepta 'admin' ('admin123') o 'prueba' ('prueba123')
    password: str = "prueba123"


class ActivateMangalaRequest(BaseModel):
    pen_name: str
    display_name: str
    creator_role: str = "INTEGRAL"
    phone_sms_verified: str
    bank_name: str = "Banco Atlántida (HN)"
    bank_account_masked: str = "****-4821"
    bank_currency: str = "HNL"
    bio: Optional[str] = "Creador original en MangaLa."
    sworn_originality: bool = True


@router.post("/register")
def register_native(payload: RegisterRequest, session: Session = Depends(get_session)):
    """M1 / W2: Registro nativo en 3FN con usuario, correo, contraseña (SIN OAuth2) y edad inmutable (+16)."""
    existing = session.exec(
        select(User).where(
            or_(User.email == payload.email, User.username == payload.username)
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre de usuario o correo ya está registrado.",
        )

    if not session.get(Country, payload.country_code):
        payload.country_code = "HN"

    is_over_16 = calculate_is_over_16(payload.birth_date)
    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        birth_date=payload.birth_date,
        is_over_16=is_over_16,
        country_code=payload.country_code,
        role="READER",
        status="ACTIVE",
        token_balance=120,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    for slug in payload.favorite_tags:
        tag = session.exec(select(Tag).where(Tag.slug == slug)).first()
        if not tag:
            tag = Tag(slug=slug, display_name=slug.lstrip("#"), tag_type="THEME")
            session.add(tag)
            session.commit()
            session.refresh(tag)
        session.add(UserFavoriteTag(user_id=user.id, tag_id=tag.id))

    session.add(
        SecurityAuditLog(
            actor_user_id=user.id,
            action="USER_REGISTERED",
            target_user_id=user.id,
            severity="INFO",
            details=f"Registro nativo exitoso para @{user.username} ({user.country_code}).",
        )
    )
    session.commit()

    token = create_access_token(user.id, user.username, user.email, user.is_over_16, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "landing_view": "M2",
        "user": user,
    }


@router.post("/login")
def login_native(payload: LoginRequest, session: Session = Depends(get_session)):
    """
    M1 / W2 / SA1: Login nativo (SIN OAuth2).
    - SuperAdmin: identifier='admin' / password='admin123' -> redirige directo a SA1 (Dashboard de Ingresos).
    - Mangala/Lector de prueba: identifier='prueba' / password='prueba123' -> redirige a W3 / M2.
    """
    user = session.exec(
        select(User).where(
            or_(User.username == payload.identifier, User.email == payload.identifier)
        )
    ).first()
    if not user or not verify_password(payload.password, user.password_hash):
        session.add(
            SecurityAuditLog(
                action="LOGIN_FAILED",
                severity="WARN",
                details=f"Intento fallido de inicio de sesión para identificador '{payload.identifier}'.",
            )
        )
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas. Usa 'admin' / 'admin123' (SuperAdmin) o 'prueba' / 'prueba123' (Mangala/Lector).",
        )

    if user.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"La cuenta @{user.username} se encuentra en estado {user.status}.",
        )

    user.last_login_at = datetime.utcnow()
    session.add(user)
    session.add(
        SecurityAuditLog(
            actor_user_id=user.id,
            action="LOGIN_OK",
            target_user_id=user.id,
            severity="INFO",
            details=f"Inicio de sesión exitoso de @{user.username} con rol {user.role}.",
        )
    )
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id, user.username, user.email, user.is_over_16, user.role)
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == user.id)
    ).first()

    landing_view = "SA1" if user.role == "SUPERADMIN" else ("W3" if profile else "W4")
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "landing_view": landing_view,
        "user": user,
        "mangala_profile": profile,
    }


@router.get("/me")
def get_me_full_normalized(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Devuelve todos los datos normalizados (3FN) del usuario actual (por defecto 'prueba')."""
    country = session.get(Country, current_user.country_code)
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()

    fav_tag_links = session.exec(
        select(UserFavoriteTag).where(UserFavoriteTag.user_id == current_user.id)
    ).all()
    fav_tags = [session.get(Tag, link.tag_id) for link in fav_tag_links]

    top_fav_links = session.exec(
        select(UserTopFavorite)
        .where(UserTopFavorite.user_id == current_user.id)
        .order_by(UserTopFavorite.rank_slot)
    ).all()
    top_4_works = [
        {"rank_slot": item.rank_slot, "work": session.get(Work, item.work_id)}
        for item in top_fav_links
    ]

    badges = session.exec(
        select(UserBadge).where(UserBadge.user_id == current_user.id)
    ).all()
    curated_lists = session.exec(
        select(CuratedList).where(CuratedList.owner_user_id == current_user.id)
    ).all()
    offline_vault = session.exec(
        select(OfflineEncryptedDownload).where(
            OfflineEncryptedDownload.user_id == current_user.id
        )
    ).all()
    ledger = session.exec(
        select(TokenLedger)
        .where(TokenLedger.user_id == current_user.id)
        .order_by(TokenLedger.id.desc())
    ).all()

    return {
        "user": current_user,
        "country": country,
        "mangala_profile": profile,
        "favorite_tags": [t.slug for t in fav_tags if t],
        "passport_top_4_works": top_4_works,
        "badges": badges,
        "curated_lists": curated_lists,
        "offline_encrypted_downloads": offline_vault,
        "token_ledger_history": ledger,
    }


@router.post("/activate-mangala")
def activate_mangala_profile(
    payload: ActivateMangalaRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W2 / M9: Activa o actualiza el perfil de creador Mangala en 3FN."""
    if not payload.sworn_originality:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar la Declaración Jurada de Obra 100% Original.",
        )

    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()

    if profile:
        profile.pen_name = payload.pen_name
        profile.display_name = payload.display_name
        profile.creator_role = payload.creator_role
        profile.phone_sms_verified = payload.phone_sms_verified
        profile.bank_name = payload.bank_name
        profile.bank_account_masked = payload.bank_account_masked
        profile.bank_currency = payload.bank_currency
        profile.bio = payload.bio or profile.bio
    else:
        profile = MangalaProfile(
            user_id=current_user.id,
            pen_name=payload.pen_name,
            display_name=payload.display_name,
            creator_role=payload.creator_role,
            phone_sms_verified=payload.phone_sms_verified,
            bank_name=payload.bank_name,
            bank_account_masked=payload.bank_account_masked,
            bank_currency=payload.bank_currency,
            bio=payload.bio or "Creador original en MangaLa.",
            sworn_originality=True,
        )
        session.add(profile)

    if current_user.role == "READER":
        current_user.role = "MANGALA"
        session.add(current_user)

    session.commit()
    session.refresh(profile)
    return {"status": "ok", "mangala_profile": profile}
