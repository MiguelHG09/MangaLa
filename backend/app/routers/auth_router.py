from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, select

from ..auth import (
    calculate_is_over_16,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from ..database import get_session
from ..models import MangalaProfile, User

router = APIRouter(prefix="/api/auth", tags=["1. Autenticación Nativa y Perfiles (M1, W2, M9)"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    birth_date: date
    country_code: str = "HN"
    favorite_genres: str = "Fantasía Mesoamericana,Acción"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ActivateMangalaRequest(BaseModel):
    pen_name: str
    display_name: str
    creator_role: str = "INTEGRAL"
    phone_sms_verified: str
    bank_name: str
    bank_account_ref: str
    bio: Optional[str] = "Creador original en MangaLa."
    sworn_originality: bool = True


@router.post("/register")
def register_native(payload: RegisterRequest, session: Session = Depends(get_session)):
    """M1 / W2: Registro nativo con correo y contraseña (SIN OAuth2) y edad inmutable (+16)."""
    existing = session.exec(select(User).where(User.email == payload.email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una cuenta registrada con este correo.",
        )

    is_over_16 = calculate_is_over_16(payload.birth_date)
    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        birth_date=payload.birth_date,
        is_over_16=is_over_16,
        country_code=payload.country_code,
        favorite_genres=payload.favorite_genres,
        token_balance=120,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id, user.email, user.is_over_16)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "birth_date_immutable": str(user.birth_date),
            "is_over_16": user.is_over_16,
            "country_code": user.country_code,
            "token_balance": user.token_balance,
        },
    }


@router.post("/login")
def login_native(payload: LoginRequest, session: Session = Depends(get_session)):
    """M1 / W2: Inicio de sesión nativo con correo y contraseña (SIN OAuth2)."""
    user = session.exec(select(User).where(User.email == payload.email)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas.",
        )

    token = create_access_token(user.id, user.email, user.is_over_16)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "is_over_16": user.is_over_16,
            "country_code": user.country_code,
            "token_balance": user.token_balance,
        },
    }


@router.get("/me")
def get_me(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    return {
        "user": current_user,
        "mangala_profile": profile,
    }


@router.post("/activate-mangala")
def activate_mangala_profile(
    payload: ActivateMangalaRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W2 / M9: Activa o actualiza el perfil de creador Mangala (1 teléfono = 1 cuenta + Declaración Jurada)."""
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
        profile.bank_account_ref = payload.bank_account_ref
        profile.bio = payload.bio or profile.bio
    else:
        profile = MangalaProfile(
            user_id=current_user.id,
            pen_name=payload.pen_name,
            display_name=payload.display_name,
            creator_role=payload.creator_role,
            country_code=current_user.country_code,
            phone_sms_verified=payload.phone_sms_verified,
            bank_name=payload.bank_name,
            bank_account_ref=payload.bank_account_ref,
            bio=payload.bio or "Creador original en MangaLa.",
            sworn_originality=True,
        )
        session.add(profile)

    session.commit()
    session.refresh(profile)
    return {"status": "ok", "mangala_profile": profile}
