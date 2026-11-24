import re
from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import func
from sqlmodel import Session, select

from .. import finance
from ..auth import calculate_is_over_16, get_current_superadmin, hash_password
from ..database import get_session
from ..models import (
    Category,
    Chapter,
    CommerceOrder,
    CommerceOrderItem,
    Country,
    CreatorEarning,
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
from ..visibility import public_profile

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
# Cada fila del desglose: (fuente en creator_earnings, título, regla de reparto)
REVENUE_STREAMS = [
    ("CHAPTER_UNLOCK", "Desbloqueo de capítulos con Tokens", "70% Mangala / 30% Plataforma"),
    ("TIP", "Propinas directas en votos", "90% Mangala / 10% Plataforma"),
    ("PRESALE", "Balam Escrow — Preventa de tomos físicos", "90% Mangala / 10% Plataforma"),
    ("DIGITAL_VOLUME", "Tomos digitales", "70% Mangala / 30% Plataforma"),
    ("MERCH", "Merch oficial", "30% regalía Mangala / 70% Plataforma"),
]
# Transiciones válidas de un retiro (SA1).
PAYOUT_TRANSITIONS = {
    "PENDING_REVIEW": {"APPROVED", "PAID", "REJECTED"},
    "APPROVED": {"PAID", "REJECTED"},
}


@router.get("/dashboard")
def get_superadmin_revenue_dashboard(
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA1 (HU-34): vista inicial del SuperAdmin. Todas las cifras salen de los libros reales:
    commerce_orders (lo cobrado), creator_earnings (reparto) y presale_campaigns (escrow).
    """
    orders = session.exec(select(CommerceOrder).order_by(CommerceOrder.id.desc())).all()
    valid_orders = [o for o in orders if o.refunded_at is None and o.escrow_status != "REFUNDED"]
    gmv = sum(o.total_usd for o in valid_orders)
    store_fees = sum(o.store_fee_usd for o in valid_orders)
    subs_orders = [o for o in valid_orders if o.order_category in ("SUBSCRIPTION", "PASS")]
    subs_gross = sum(o.total_usd for o in subs_orders)
    subs_net = subs_gross - sum(o.store_fee_usd for o in subs_orders)

    sums = {
        src: (g or 0.0, s or 0.0, p or 0.0, n or 0.0)
        for src, g, s, p, n in session.exec(
            select(CreatorEarning.source_type, func.sum(CreatorEarning.gross_usd), func.sum(CreatorEarning.store_fee_usd),
                   func.sum(CreatorEarning.platform_fee_usd), func.sum(CreatorEarning.net_usd))
            .group_by(CreatorEarning.source_type)
        ).all()
    }
    revenue_breakdown = []
    platform_commission = 0.0
    creator_net = 0.0
    for source, title, rule in REVENUE_STREAMS:
        gross, _store, platform, net = sums.get(source, (0.0, 0.0, 0.0, 0.0))
        platform_commission += platform
        creator_net += net
        revenue_breakdown.append({
            "stream": f"{title} ({rule})", "source_type": source, "gross_usd": finance.usd(gross),
            "platform_fee_usd": finance.usd(platform), "creator_net_usd": finance.usd(net),
        })
    revenue_breakdown.append({
        "stream": "Suscripciones Pase MangaLa y Mangala Pro (100% Plataforma, tras comisión de tienda)",
        "source_type": "SUBSCRIPTION", "gross_usd": finance.usd(subs_gross),
        "platform_fee_usd": finance.usd(subs_net), "creator_net_usd": 0.0,
    })

    presales = session.exec(select(PresaleCampaign).order_by(PresaleCampaign.id)).all()
    presales.sort(key=lambda p: p.escrow_status != "COLLECTING_IN_ESCROW")  # las abiertas primero
    escrow_held = sum(p.reserved_copies * p.unit_price_usd for p in presales if p.escrow_status == "COLLECTING_IN_ESCROW")

    withdrawals = session.exec(select(CreatorPayoutWithdrawal).order_by(CreatorPayoutWithdrawal.id.desc())).all()
    withdrawals.sort(key=lambda w: w.status not in ("PENDING_REVIEW", "APPROVED"))  # pendientes primero
    payout_rows = []
    for w in withdrawals:
        author = session.get(MangalaProfile, w.mangala_profile_id)
        payout_rows.append({
            "withdrawal": w,
            "author": public_profile(author),
            "author_balance": finance.author_balance(session, author.id) if author else None,
            "allowed_decisions": sorted(PAYOUT_TRANSITIONS.get(w.status, set())),
        })

    users = session.exec(select(User)).all()
    tokens_outstanding = sum(u.token_balance for u in users if u.role != "SUPERADMIN")
    rate = finance.config(session, "EXCHANGE_RATE_HNL")
    net_revenue = platform_commission + subs_net
    pending = [w for w in withdrawals if w.status in ("PENDING_REVIEW", "APPROVED")]
    return {
        "kpis": {
            "total_gmv_usd": finance.usd(gmv),
            "total_gmv_hnl": finance.usd(gmv * rate),
            "platform_net_revenue_usd": finance.usd(net_revenue),
            "platform_net_revenue_hnl": finance.usd(net_revenue * rate),
            "store_fees_usd": finance.usd(store_fees),
            "creator_net_usd": finance.usd(creator_net),
            "balam_escrow_held_usd": finance.usd(escrow_held),
            "balam_escrow_held_hnl": finance.usd(escrow_held * rate),
            "tokens_outstanding": tokens_outstanding,
            "tokens_outstanding_usd": finance.usd(tokens_outstanding * finance.config(session, "TOKEN_VALUE_USD")),
            "pending_payouts_count": len(pending),
            "pending_payouts_usd": finance.usd(sum(w.amount_usd for w in pending)),
            "active_users_count": len([u for u in users if u.status == "ACTIVE"]),
            "works_in_review_count": len(session.exec(select(Work.id).where(Work.moderation_status == "IN_REVIEW")).all()),
        },
        "revenue_breakdown": revenue_breakdown,
        "presale_campaigns": presales,
        "payout_withdrawals": payout_rows,
        "recent_orders": orders[:10],
        "simulated_payments": True,
    }


@router.post("/payouts/{withdrawal_id}/review")
def review_creator_payout(
    withdrawal_id: int,
    payload: PayoutReviewRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA1 (HU-34): decide un retiro. PENDING_REVIEW → APPROVED | PAID | REJECTED; APPROVED → PAID | REJECTED.
    PAID y REJECTED son finales. Al rechazar, el monto vuelve al saldo disponible del autor.
    """
    decision = (payload.decision or "").upper()
    if decision not in ("APPROVED", "PAID", "REJECTED"):
        raise HTTPException(status_code=400, detail="Decisión inválida (APPROVED, PAID o REJECTED).")
    withdrawal = session.exec(
        select(CreatorPayoutWithdrawal).where(CreatorPayoutWithdrawal.id == withdrawal_id)
        .with_for_update().execution_options(populate_existing=True)
    ).first()
    if not withdrawal:
        raise HTTPException(status_code=404, detail="Solicitud de retiro no encontrada.")
    if decision not in PAYOUT_TRANSITIONS.get(withdrawal.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"El retiro {withdrawal.withdrawal_folio} ya está en {withdrawal.status}: no se puede pasar a {decision}.",
        )

    previous = withdrawal.status
    withdrawal.status = decision
    withdrawal.reviewed_by_admin_id = admin.id
    withdrawal.review_note = (payload.review_note or "").strip()[:500]
    withdrawal.reviewed_at = datetime.utcnow()
    session.add(withdrawal)
    profile = session.get(MangalaProfile, withdrawal.mangala_profile_id)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="PAYOUT_REVIEWED",
            target_user_id=profile.user_id if profile else None,
            severity="WARN" if decision == "REJECTED" else "INFO",
            details=f"Retiro {withdrawal.withdrawal_folio} (${withdrawal.amount_usd:.2f} USD): {previous} -> {decision}.",
        )
    )
    session.flush()
    balance = finance.sync_profile_cache(session, profile) if profile else None
    session.commit()
    session.refresh(withdrawal)
    return {"status": "ok", "withdrawal": withdrawal, "author_balance": balance}


@router.post("/presales/{campaign_id}/settle")
def settle_presale_campaign(
    campaign_id: int,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA1 / SA3 (HU-07): cierra una preventa de Balam Escrow.
    - Meta alcanzada → IN_PRINTING (orden a la imprenta; las regalías se liberan en la fecha de cierre).
    - Meta no alcanzada al vencer el plazo → REFUNDED: reembolso del 100 % y se compensan las ganancias.
    """
    campaign = session.exec(
        select(PresaleCampaign).where(PresaleCampaign.id == campaign_id)
        .with_for_update().execution_options(populate_existing=True)
    ).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaña de preventa no encontrada.")
    if campaign.escrow_status != "COLLECTING_IN_ESCROW":
        raise HTTPException(status_code=409, detail=f"La campaña ya se cerró ({campaign.escrow_status}).")
    now = datetime.utcnow()
    goal_reached = campaign.reserved_copies >= campaign.goal_copies
    if not goal_reached and campaign.closes_at is not None and campaign.closes_at > now:
        raise HTTPException(
            status_code=409,
            detail=f"La campaña sigue abierta hasta {campaign.closes_at:%Y-%m-%d} y aún no llega a la meta "
                   f"({campaign.reserved_copies}/{campaign.goal_copies}).",
        )

    order_ids = session.exec(
        select(CommerceOrderItem.order_id).where(CommerceOrderItem.presale_campaign_id == campaign.id)
    ).all()
    orders = session.exec(
        select(CommerceOrder).where(CommerceOrder.id.in_(list(set(order_ids))), CommerceOrder.escrow_status == "HELD_ESCROW")
    ).all() if order_ids else []

    refunded_usd = 0.0
    if goal_reached:
        campaign.escrow_status = "IN_PRINTING"
        for order in orders:
            order.escrow_status = "COMPLETED"
            session.add(order)
    else:
        campaign.escrow_status = "REFUNDED"
        for order in orders:
            order.escrow_status = "REFUNDED"
            order.refunded_at = now
            refunded_usd += order.total_usd
            session.add(order)
            # creator_earnings es de solo inserción: se inserta la fila contraria de cada ganancia.
            for e in session.exec(
                select(CreatorEarning).where(CreatorEarning.order_id == order.id, CreatorEarning.source_type == "PRESALE")
            ).all():
                session.add(CreatorEarning(
                    mangala_profile_id=e.mangala_profile_id, source_type="PRESALE", work_id=e.work_id,
                    order_id=order.id, gross_usd=-e.gross_usd, store_fee_usd=-e.store_fee_usd,
                    platform_fee_usd=-e.platform_fee_usd, split_pct=e.split_pct, net_usd=-e.net_usd,
                    available_at=e.available_at,
                ))
    session.add(campaign)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="PRESALE_SETTLED",
            severity="INFO" if goal_reached else "WARN",
            details=f"Preventa '{campaign.edition_title}': {campaign.reserved_copies}/{campaign.goal_copies} copias -> "
                    f"{campaign.escrow_status}. Pedidos: {len(orders)}. Reembolsado: ${refunded_usd:.2f} USD.",
        )
    )
    session.commit()
    session.refresh(campaign)
    return {
        "status": campaign.escrow_status,
        "campaign": campaign,
        "orders_affected": len(orders),
        "refunded_usd": finance.usd(refunded_usd),
    }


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
            # Validaciones: nada negativo, porcentajes de 0 a 100, precios en Tokens enteros y mayores que cero.
            if item.numeric_value < 0:
                raise HTTPException(status_code=400, detail=f"{item.config_key} no puede ser negativo.")
            if cfg.unit == "PCT" and item.numeric_value > 100:
                raise HTTPException(status_code=400, detail=f"{item.config_key} es un porcentaje (0 a 100).")
            if cfg.unit == "TOKENS" and (item.numeric_value < 1 or item.numeric_value != int(item.numeric_value)):
                raise HTTPException(status_code=400, detail=f"{item.config_key} debe ser un número entero de Tokens mayor que cero.")
            if item.config_key in ("EXCHANGE_RATE_HNL", "TOKEN_VALUE_USD") and item.numeric_value <= 0:
                raise HTTPException(status_code=400, detail=f"{item.config_key} debe ser mayor que cero.")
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

            # La tasa de Honduras vive también en countries (se usa para cobrar en moneda local).
            if item.config_key == "EXCHANGE_RATE_HNL":
                honduras = session.get(Country, "HN")
                if honduras:
                    honduras.exchange_rate_usd = item.numeric_value
                    session.add(honduras)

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
    if payload.base_tokens < 1 or payload.bonus_tokens < 0 or payload.price_usd <= 0 or not payload.name.strip():
        raise HTTPException(
            status_code=400,
            detail="El paquete necesita nombre, al menos 1 Token base, bono de 0 o más y precio mayor que cero.",
        )

    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="TOKEN_PACKAGE_UPDATED",
            severity="INFO",
            details=f"Paquete {pkg.code}: {pkg.base_tokens}+{pkg.bonus_tokens} Tokens a ${pkg.price_usd} -> "
                    f"{payload.base_tokens}+{payload.bonus_tokens} Tokens a ${payload.price_usd}.",
        )
    )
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
