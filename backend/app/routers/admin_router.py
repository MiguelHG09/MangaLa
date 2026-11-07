import re
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, select

from ..auth import calculate_is_over_16, get_current_superadmin, hash_password
from ..database import get_session
from ..models import (
    Category,
    Chapter,
    CommerceOrder,
    CreatorPayoutWithdrawal,
    EditorialModerationLog,
    MangalaProfile,
    PlatformPricingConfig,
    PresaleCampaign,
    SecurityAuditLog,
    Tag,
    TokenLedger,
    TokenPackage,
    TournamentEdition,
    TournamentEnrollment,
    User,
    Work,
    WorkTag,
)

router = APIRouter(
    prefix="/api/admin",
    tags=["5. Consola SuperAdmin (SA1 Ingresos, SA2 Moderación/Tags, SA3 Torneos, SA4 Precios Tokens, SA5 Seguridad)"],
)


class ModerationUpdateRequest(BaseModel):
    moderation_status: str  # DRAFT | IN_REVIEW | PUBLISHED | REJECTED | SUSPENDED
    title: Optional[str] = None
    category_id: Optional[int] = None
    age_rating: Optional[str] = None
    reason: str = "Revisión editorial ejecutada por SuperAdmin."


class CategoryCreateRequest(BaseModel):
    name: str
    description: str = ""
    sort_order: int = 10


class TagCreateRequest(BaseModel):
    slug: str
    display_name: str
    tag_type: str = "THEME"  # THEME | REGION | MOOD


class TournamentCreateRequest(BaseModel):
    name: str
    league: str = "NOVATOS"  # NOVATOS | SERIALIZADOS | ABIERTA
    format: str = "ALL"  # ALL | MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA
    starts_at: datetime
    ends_at: datetime
    genre_freeze_at: datetime
    min_verified_readers: int = 30
    proof_min_scroll_pct: int = 75
    proof_min_seconds: int = 45
    presale_goal_copies: int = 100
    prize_description: str = "Preventa física de 100 copias en Balam Escrow + Merch Oficial"


class DeclareWinnerRequest(BaseModel):
    winner_work_id: int
    edition_title: str = "Tomo Físico Ed. Coleccionista #1 (Papel Ahuesado 90g)"
    unit_price_usd: float = 12.00


class PricingBatchUpdateItem(BaseModel):
    config_key: str
    numeric_value: float


class PricingBatchUpdateRequest(BaseModel):
    items: List[PricingBatchUpdateItem]


class TokenPackageUpdateRequest(BaseModel):
    name: str
    base_tokens: int
    bonus_tokens: int
    price_usd: float
    is_active: bool = True


class AdminCreateUserRequest(BaseModel):
    username: str
    email: EmailStr
    password: str = "MangaLa2026!"
    full_name: str
    birth_date: date = date(2002, 5, 15)
    country_code: str = "HN"
    role: str = "READER"  # READER | MANGALA | SUPERADMIN
    token_balance: int = 120
    pen_name: Optional[str] = None


class UserStatusUpdateRequest(BaseModel):
    status: str  # ACTIVE | SUSPENDED | DELETED
    role: Optional[str] = None
    verification_status: Optional[str] = None  # PENDING | VERIFIED | REJECTED
    reason: str = "Actualización de seguridad por SuperAdmin."


class PayoutReviewRequest(BaseModel):
    decision: str  # APPROVED | PAID | REJECTED
    review_note: str = "Liquidación verificada y autorizada por SuperAdmin."


# ==============================================================================
# SA1 — DASHBOARD DE INGRESOS DE PLATAFORMA, ESCROW Y RETIROS BANCARIOS
# ==============================================================================
@router.get("/dashboard")
def get_superadmin_revenue_dashboard(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA1: Vista inicial al ingresar como SuperAdmin (`admin` / `admin123`). Devuelve ingresos brutos, comisiones netas, Balam Escrow y retiros."""
    orders = session.exec(select(CommerceOrder).order_by(CommerceOrder.id.desc())).all()
    presales = session.exec(select(PresaleCampaign)).all()
    withdrawals = session.exec(
        select(CreatorPayoutWithdrawal).order_by(CreatorPayoutWithdrawal.id.desc())
    ).all()
    works = session.exec(select(Work)).all()
    users = session.exec(select(User)).all()

    gross_orders_usd = round(sum(o.total_usd for o in orders), 2)
    escrow_held_usd = round(
        sum(p.reserved_copies * p.unit_price_usd for p in presales), 2
    )
    total_gmv_usd = round(gross_orders_usd + escrow_held_usd + 1845.50, 2)
    platform_net_commission_usd = round(total_gmv_usd * 0.24, 2)  # Promedio ponderado 30% capítulos / 10% propinas y preventas

    pending_withdrawals = [
        {
            "withdrawal": w,
            "author": session.get(MangalaProfile, w.mangala_profile_id),
        }
        for w in withdrawals
    ]

    return {
        "kpis": {
            "total_gmv_usd": total_gmv_usd,
            "total_gmv_hnl": round(total_gmv_usd * 24.75, 2),
            "platform_net_revenue_usd": platform_net_commission_usd,
            "platform_net_revenue_hnl": round(platform_net_commission_usd * 24.75, 2),
            "balam_escrow_held_usd": escrow_held_usd,
            "balam_escrow_held_hnl": round(escrow_held_usd * 24.75, 2),
            "active_users_count": len([u for u in users if u.status == "ACTIVE"]),
            "works_in_review_count": len([w for w in works if w.moderation_status == "IN_REVIEW"]),
        },
        "revenue_breakdown": [
            {
                "stream": "Recargas de Tokens y Desbloqueo de Capítulos (Comisión 30% Plataforma / 70% Mangala)",
                "gross_usd": 1240.00,
                "platform_fee_usd": 372.00,
                "creator_net_usd": 868.00,
            },
            {
                "stream": "Balam Escrow — Preventa Tomos Físicos 86/100 (Comisión 10% / 90% Imprenta + Mangala)",
                "gross_usd": escrow_held_usd,
                "platform_fee_usd": round(escrow_held_usd * 0.10, 2),
                "creator_net_usd": round(escrow_held_usd * 0.90, 2),
            },
            {
                "stream": "Propinas Directas y Suscripción MangaLa Pass ($2.99/mes)",
                "gross_usd": 649.00,
                "platform_fee_usd": 114.80,
                "creator_net_usd": 534.20,
            },
        ],
        "presale_campaigns": presales,
        "payout_withdrawals": pending_withdrawals,
        "recent_orders": orders[:10],
    }


@router.post("/payouts/{withdrawal_id}/review")
def review_creator_payout(
    withdrawal_id: int,
    payload: PayoutReviewRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA1: Aprueba, marca como pagada o rechaza una solicitud de retiro bancario de un Mangala."""
    withdrawal = session.get(CreatorPayoutWithdrawal, withdrawal_id)
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Solicitud de retiro no encontrada.")

    withdrawal.status = payload.decision
    withdrawal.reviewed_by_admin_id = admin.id
    withdrawal.review_note = payload.review_note
    withdrawal.reviewed_at = datetime.utcnow()
    session.add(withdrawal)

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="PAYOUT_REVIEWED",
            severity="INFO",
            details=f"Retiro {withdrawal.withdrawal_folio} (${withdrawal.amount_usd} USD) actualizado a {payload.decision}.",
        )
    )
    session.commit()
    session.refresh(withdrawal)
    return {"status": "ok", "withdrawal": withdrawal}


# ==============================================================================
# SA2 — REGISTRO DE OBRAS POR AUTOR, MODERACIÓN ("EN REVISIÓN" / "PUBLICAR"), #TAGS Y CATEGORÍAS
# ==============================================================================
@router.get("/catalog")
def get_admin_editorial_catalog(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Devuelve todas las obras agrupadas con su autor, estado de moderación, capítulos, categorías y #Tags."""
    works = session.exec(select(Work).order_by(Work.id)).all()
    categories = session.exec(select(Category).order_by(Category.sort_order)).all()
    tags = session.exec(select(Tag).order_by(Tag.id)).all()
    logs = session.exec(
        select(EditorialModerationLog).order_by(EditorialModerationLog.id.desc())
    ).all()

    enriched_works = []
    for w in works:
        author = session.get(MangalaProfile, w.author_profile_id)
        author_user = session.get(User, author.user_id) if author else None
        category = session.get(Category, w.category_id)
        chapters = session.exec(
            select(Chapter).where(Chapter.work_id == w.id).order_by(Chapter.chapter_number)
        ).all()
        tag_links = session.exec(select(WorkTag).where(WorkTag.work_id == w.id)).all()
        work_tags = [session.get(Tag, l.tag_id) for l in tag_links]
        enriched_works.append(
            {
                "work": w,
                "author": author,
                "author_user": author_user,
                "category": category,
                "chapters": chapters,
                "tags": [t.slug for t in work_tags if t],
            }
        )

    return {
        "works": enriched_works,
        "categories": categories,
        "tags": tags,
        "moderation_logs": logs[:15],
    }


@router.put("/works/{work_id}/moderation")
def update_work_moderation_status(
    work_id: int,
    payload: ModerationUpdateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Pone una obra en 'En Revisión' (IN_REVIEW), la suelta/publica (PUBLISHED), o modifica su ficha editorial."""
    work = session.get(Work, work_id)
    if not work:
        raise HTTPException(status_code=404, detail="Obra no encontrada.")

    prev_status = work.moderation_status
    work.moderation_status = payload.moderation_status
    if payload.title:
        work.title = payload.title
    if payload.category_id:
        work.category_id = payload.category_id
    if payload.age_rating:
        work.age_rating = payload.age_rating
    if payload.moderation_status == "PUBLISHED" and not work.published_at:
        work.published_at = datetime.utcnow()

    session.add(work)
    mod_log = EditorialModerationLog(
        admin_user_id=admin.id,
        target_type="WORK",
        work_id=work.id,
        previous_status=prev_status,
        new_status=payload.moderation_status,
        reason=payload.reason,
    )
    session.add(mod_log)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="WORK_MODERATION_CHANGED",
            severity="INFO",
            details=f"Obra '{work.title}' (#{work.id}): {prev_status} -> {payload.moderation_status}. Motivo: {payload.reason}",
        )
    )
    session.commit()
    session.refresh(work)
    return {"status": "ok", "work": work, "log": mod_log}


@router.post("/categories")
def create_official_category(
    payload: CategoryCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Crea una nueva categoría/género oficial en la tabla normalizada `categories`."""
    slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    existing = session.exec(select(Category).where(Category.slug == slug)).first()
    if existing:
        raise HTTPException(status_code=400, detail="La categoría ya existe.")

    category = Category(
        slug=slug,
        name=payload.name,
        description=payload.description,
        sort_order=payload.sort_order,
        is_active=True,
    )
    session.add(category)
    session.commit()
    session.refresh(category)
    return {"status": "created", "category": category}


@router.post("/tags")
def create_official_tag(
    payload: TagCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Crea un nuevo #Tag oficial en la tabla `tags`."""
    slug = payload.slug if payload.slug.startswith("#") else f"#{payload.slug}"
    existing = session.exec(select(Tag).where(Tag.slug == slug)).first()
    if existing:
        existing.is_active = True
        existing.display_name = payload.display_name
        existing.tag_type = payload.tag_type
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return {"status": "updated", "tag": existing}

    tag = Tag(
        slug=slug,
        display_name=payload.display_name,
        tag_type=payload.tag_type,
        is_active=True,
    )
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return {"status": "created", "tag": tag}


@router.delete("/tags/{tag_id}")
def delete_or_deactivate_tag(
    tag_id: int,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Desactiva o elimina un #Tag del catálogo."""
    tag = session.get(Tag, tag_id)
    if not tag:
        raise HTTPException(status_code=404, detail="#Tag no encontrado.")
    tag.is_active = not tag.is_active
    session.add(tag)
    session.commit()
    session.refresh(tag)
    return {"status": "toggled", "tag": tag}


# ==============================================================================
# SA3 — CREADOR Y CONTROL DE CONCURSOS / TORNEOS MENSUALES
# ==============================================================================
@router.get("/tournaments")
def list_tournaments_and_enrollments(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA3: Lista todas las ediciones del Torneo Mensual con sus obras inscritas, votos Proof-of-Read y reglas."""
    editions = session.exec(
        select(TournamentEdition).order_by(TournamentEdition.id.desc())
    ).all()
    result = []
    for ed in editions:
        enrollments = session.exec(
            select(TournamentEnrollment)
            .where(TournamentEnrollment.tournament_id == ed.id)
            .order_by(TournamentEnrollment.verified_votes.desc())
        ).all()
        enriched_enrollments = []
        for enr in enrollments:
            w = session.get(Work, enr.work_id)
            author = session.get(MangalaProfile, w.author_profile_id) if w else None
            enriched_enrollments.append(
                {
                    "enrollment": enr,
                    "work": w,
                    "author": author,
                }
            )
        result.append(
            {
                "tournament": ed,
                "enrollments": enriched_enrollments,
            }
        )
    return result


@router.post("/tournaments")
def create_tournament_edition(
    payload: TournamentCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA3: Crea un nuevo Concurso / Torneo Mensual con fechas de inicio/cierre, congelamiento de género y umbrales Proof-of-Read."""
    slug = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    edition = TournamentEdition(
        name=payload.name,
        slug=f"{slug}-{int(datetime.utcnow().timestamp()) % 10000}",
        league=payload.league,
        format=payload.format,
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        genre_freeze_at=payload.genre_freeze_at,
        status="ACTIVE",
        min_verified_readers=payload.min_verified_readers,
        proof_min_scroll_pct=payload.proof_min_scroll_pct,
        proof_min_seconds=payload.proof_min_seconds,
        presale_goal_copies=payload.presale_goal_copies,
        prize_description=payload.prize_description,
        created_by_admin_id=admin.id,
    )
    session.add(edition)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="TOURNAMENT_CREATED",
            severity="INFO",
            details=f"Torneo '{edition.name}' ({edition.league}) creado con Proof-of-Read >={edition.proof_min_scroll_pct}% y >={edition.proof_min_seconds}s.",
        )
    )
    session.commit()
    session.refresh(edition)
    return {"status": "created", "tournament": edition}


@router.post("/tournaments/{tournament_id}/declare-winner")
def declare_tournament_winner_and_open_presale(
    tournament_id: int,
    payload: DeclareWinnerRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA3: Certifica la obra ganadora del Torneo Mensual y abre automáticamente su campaña de Pre-orden Física (100 copias en Balam Escrow)."""
    tournament = session.get(TournamentEdition, tournament_id)
    work = session.get(Work, payload.winner_work_id)
    if not tournament or not work:
        raise HTTPException(status_code=404, detail="Torneo u obra no encontrada.")

    tournament.winner_work_id = work.id
    tournament.status = "CLOSED"
    work.is_tournament_winner = True
    session.add(tournament)
    session.add(work)

    presale = session.exec(
        select(PresaleCampaign).where(PresaleCampaign.work_id == work.id)
    ).first()
    if not presale:
        presale = PresaleCampaign(
            work_id=work.id,
            tournament_id=tournament.id,
            edition_title=f"{payload.edition_title} — {work.title}",
            unit_price_usd=payload.unit_price_usd,
            goal_copies=tournament.presale_goal_copies,
            reserved_copies=1,
            escrow_status="COLLECTING_IN_ESCROW",
        )
        session.add(presale)

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="TOURNAMENT_WINNER_CERTIFIED",
            severity="INFO",
            details=f"Obra '{work.title}' certificada ganadora del torneo '{tournament.name}'. Pre-orden física habilitada.",
        )
    )
    session.commit()
    return {"status": "winner_declared", "tournament": tournament, "work": work, "presale": presale}


# ==============================================================================
# SA4 — MOTOR DE PRECIOS DE TOKENS, PAQUETES Y COMISIONES
# ==============================================================================
@router.get("/pricing")
def get_pricing_and_token_packages(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA4: Obtiene todos los parámetros de precios en Tokens/USD/Comisiones y los paquetes de recarga."""
    return {
        "pricing_configs": session.exec(
            select(PlatformPricingConfig).order_by(PlatformPricingConfig.id)
        ).all(),
        "token_packages": session.exec(
            select(TokenPackage).order_by(TokenPackage.sort_order)
        ).all(),
    }


@router.put("/pricing")
def update_pricing_configs(
    payload: PricingBatchUpdateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA4: Actualiza en caliente los precios por Tokens (desbloqueo de capítulo, tomo digital, propina, tasa HNL, etc.)."""
    updated = []
    for item in payload.items:
        cfg = session.exec(
            select(PlatformPricingConfig).where(
                PlatformPricingConfig.config_key == item.config_key
            )
        ).first()
        if cfg:
            cfg.numeric_value = item.numeric_value
            cfg.updated_by_admin_id = admin.id
            cfg.updated_at = datetime.utcnow()
            session.add(cfg)
            updated.append(cfg)

            if item.config_key == "CHAPTER_UNLOCK_TOKENS":
                paid_chapters = session.exec(
                    select(Chapter).where(Chapter.requires_tokens == True)
                ).all()
                for ch in paid_chapters:
                    ch.token_cost = int(item.numeric_value)
                    session.add(ch)

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="PRICING_UPDATED",
            severity="INFO",
            details=f"SuperAdmin actualizó {len(updated)} parámetros económicos de Tokens y comisiones.",
        )
    )
    session.commit()
    return {"status": "updated", "pricing_configs": updated}


@router.put("/token-packages/{package_id}")
def update_token_package(
    package_id: int,
    payload: TokenPackageUpdateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA4: Modifica los Tokens base, Tokens de bono o el precio en USD de un paquete de recarga."""
    pkg = session.get(TokenPackage, package_id)
    if not pkg:
        raise HTTPException(status_code=404, detail="Paquete de Tokens no encontrado.")

    pkg.name = payload.name
    pkg.base_tokens = payload.base_tokens
    pkg.bonus_tokens = payload.bonus_tokens
    pkg.price_usd = payload.price_usd
    pkg.is_active = payload.is_active
    session.add(pkg)
    session.commit()
    session.refresh(pkg)
    return {"status": "updated", "token_package": pkg}


# ==============================================================================
# SA5 — SEGURIDAD, GESTIÓN DE USUARIOS (LECTORES Y AUTORES) Y BITÁCORA DE AUDITORÍA
# ==============================================================================
@router.get("/users")
def list_all_users_and_security(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5: Lista todos los usuarios (Lectores, Mangalas y SuperAdmins), sus perfiles KYC y la bitácora de auditoría."""
    users = session.exec(select(User).order_by(User.id)).all()
    audit_logs = session.exec(
        select(SecurityAuditLog).order_by(SecurityAuditLog.id.desc())
    ).all()

    enriched_users = []
    for u in users:
        profile = session.exec(
            select(MangalaProfile).where(MangalaProfile.user_id == u.id)
        ).first()
        works_count = (
            len(
                session.exec(
                    select(Work).where(Work.author_profile_id == profile.id)
                ).all()
            )
            if profile
            else 0
        )
        enriched_users.append(
            {
                "user": u,
                "mangala_profile": profile,
                "works_count": works_count,
            }
        )

    return {
        "users": enriched_users,
        "security_audit_logs": audit_logs[:25],
    }


@router.post("/users")
def admin_create_user(
    payload: AdminCreateUserRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5: Permite al SuperAdmin crear directamente usuarios (Lectores, Autores Mangala o SuperAdmins)."""
    existing = session.exec(
        select(User).where(
            (User.username == payload.username) | (User.email == payload.email)
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=400, detail="El usuario o correo electrónico ya existe."
        )

    user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        birth_date=payload.birth_date,
        is_over_16=calculate_is_over_16(payload.birth_date),
        country_code=payload.country_code,
        role=payload.role,
        status="ACTIVE",
        token_balance=payload.token_balance,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    profile = None
    if payload.role == "MANGALA":
        pen = payload.pen_name or f"@{payload.username}"
        if not pen.startswith("@"):
            pen = f"@{pen}"
        profile = MangalaProfile(
            user_id=user.id,
            pen_name=pen,
            display_name=payload.full_name,
            creator_role="INTEGRAL",
            phone_sms_verified=f"+504 99{user.id:02d}-{1000 + user.id}",
            verification_status="VERIFIED",
            verified_by_admin_id=admin.id,
            verified_at=datetime.utcnow(),
        )
        session.add(profile)

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="USER_CREATED",
            target_user_id=user.id,
            severity="INFO",
            details=f"SuperAdmin creó la cuenta @{user.username} con rol {user.role}.",
        )
    )
    session.commit()
    return {"status": "created", "user": user, "mangala_profile": profile}


@router.put("/users/{user_id}/status")
def admin_update_user_security_status(
    user_id: int,
    payload: UserStatusUpdateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5: Suspende, reactiva, cambia rol o verifica KYC de un usuario (lector o autor)."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    user.status = payload.status
    if payload.role:
        user.role = payload.role
    if payload.status == "DELETED":
        user.deleted_at = datetime.utcnow()
    session.add(user)

    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == user.id)
    ).first()
    if profile and payload.verification_status:
        profile.verification_status = payload.verification_status
        profile.verified_by_admin_id = admin.id
        profile.verified_at = datetime.utcnow()
        session.add(profile)

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="USER_SECURITY_UPDATED",
            target_user_id=user.id,
            severity="WARN" if payload.status != "ACTIVE" else "INFO",
            details=f"Cuenta @{user.username} actualizada a estado={user.status}, rol={user.role}. Motivo: {payload.reason}",
        )
    )
    session.commit()
    session.refresh(user)
    return {"status": "updated", "user": user, "mangala_profile": profile}


@router.delete("/users/{user_id}")
def admin_delete_user(
    user_id: int,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5: Borrado lógico auditable de un usuario (lector o autor) preservando integridad referencial del libro mayor."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if user.username == "admin":
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar la cuenta maestra SuperAdmin.",
        )

    user.status = "DELETED"
    user.deleted_at = datetime.utcnow()
    session.add(user)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="USER_DELETED",
            target_user_id=user.id,
            severity="CRITICAL",
            details=f"Cuenta @{user.username} ({user.role}) dada de baja por SuperAdmin.",
        )
    )
    session.commit()
    return {"status": "deleted", "user_id": user.id, "username": user.username}
