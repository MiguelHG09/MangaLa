import re
import secrets
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import finance, jobs, torneo
from ..auth import calculate_is_over_16, get_current_superadmin, hash_password
from ..database import get_session
from ..models import (
    Category,
    Chapter,
    CommerceOrder,
    ContentReport,
    Country,
    CreatorEarning,
    CreatorPayoutWithdrawal,
    CuratedList,
    EditorialModerationLog,
    MangalaProfile,
    PageComment,
    PlatformPricingConfig,
    PresaleCampaign,
    SecurityAuditLog,
    Tag,
    TokenPackage,
    TournamentEdition,
    TournamentEnrollment,
    TournamentVote,
    User,
    Work,
    WorkTag,
)
from ..visibility import public_profile
from ..validation import audit, bad, choice, clean_text, naive_utc
from .auth_router import MIN_AGE, USERNAME_RE, set_new_password, validate_password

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
    format: str = "ALL"  # ALL | MANGA_COMIC | WEBTOON_VERTICAL | NOVELA_LIGERA | ONE_SHOT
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
    # Si no se envía, se usa el precio de preventa configurado en SA4 (PRESALE_UNIT_USD).
    unit_price_usd: Optional[float] = None
    # El torneo todavía no cierra: hay que confirmarlo explícitamente para certificar antes de tiempo.
    force_early_close: bool = False


class EnrollmentReviewRequest(BaseModel):
    """SA3: entradas del SuperAdmin para el puntaje oficial (HU-23: 10 % evaluación editorial)."""

    editorial_score: Optional[float] = None  # 0 a 100
    disqualified: Optional[bool] = None
    reason: str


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
    """Sin contraseña ni fecha de nacimiento por defecto: el SuperAdmin las escribe (o genera) en SA5."""

    username: str
    email: EmailStr
    password: str
    full_name: str
    birth_date: date
    country_code: str = "HN"
    role: str = "READER"  # READER | SUPERADMIN (las cuentas Mangala se activan desde W2)
    token_balance: int = 0


class UserStatusUpdateRequest(BaseModel):
    status: str  # ACTIVE | SUSPENDED (la baja va por DELETE /users/{id})
    role: Optional[str] = None
    reason: str = "Actualización de seguridad por SuperAdmin."


class KycDecisionRequest(BaseModel):
    decision: str  # VERIFIED | REJECTED
    note: str = ""


class ReportResolveRequest(BaseModel):
    decision: str  # HIDE (ocultar el contenido) | KEEP (mantenerlo)
    note: str


class PayoutReviewRequest(BaseModel):
    decision: str  # APPROVED | PAID | REJECTED
    review_note: str = "Liquidación verificada y autorizada por SuperAdmin."


# ==============================================================================
# Reglas compartidas de la consola
# ==============================================================================
MODERATION_STATUSES = ("DRAFT", "IN_REVIEW", "PUBLISHED", "REJECTED", "SUSPENDED")
AGE_RATINGS = ("ATP", "PLUS_13", "PLUS_16")  # +18 / NSFW prohibido en MangaLa
TAG_TYPES = ("THEME", "REGION", "MOOD")
LEAGUES = ("NOVATOS", "SERIALIZADOS", "ABIERTA")
TOURNAMENT_FORMATS = ("ALL", "MANGA_COMIC", "WEBTOON_VERTICAL", "NOVELA_LIGERA", "ONE_SHOT")
TOURNAMENT_MIN_DAYS = 7
TOURNAMENT_MAX_DAYS = 62
PRESALE_CAMPAIGN_DAYS = 30
ADMIN_GRANT_MAX_TOKENS = 1000
TAG_RE = re.compile(r"^#[\w-]{2,40}$")


# Validaciones compartidas con el resto de routers (app/validation.py).
_bad, _text, _choice, _naive_utc = bad, clean_text, choice, naive_utc


def _audit(session: Session, admin: User, action: str, details: str,
           target_user_id: Optional[int] = None, severity: str = "INFO") -> None:
    audit(session, admin.id, action, details, target_user_id=target_user_id, severity=severity)


def _guard_target(admin: User, target: User, action: str) -> None:
    """
    Auto-protección de la consola: nadie se suspende, se borra ni se cambia el rol a sí mismo
    (siempre queda al menos un SuperAdmin activo), y las cuentas SUPERADMIN no se tocan desde SA5:
    si una se ve comprometida, la baja la hace el responsable de infraestructura en la base de datos.
    """
    if target.id == admin.id:
        _bad(f"No puedes {action} tu propia cuenta.")
    if target.role == "SUPERADMIN":
        _bad("Las cuentas SUPERADMIN están protegidas: no se modifican desde la consola.", status.HTTP_403_FORBIDDEN)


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

    profile = session.get(MangalaProfile, withdrawal.mangala_profile_id)
    if decision in ("APPROVED", "PAID") and (not profile or profile.verification_status != "VERIFIED"):
        raise HTTPException(
            status_code=409,
            detail="El KYC de este autor no está verificado: apruébalo en Seguridad y Usuarios o rechaza el retiro.",
        )

    previous = withdrawal.status
    withdrawal.status = decision
    withdrawal.reviewed_by_admin_id = admin.id
    withdrawal.review_note = (payload.review_note or "").strip()[:500]
    withdrawal.reviewed_at = datetime.utcnow()
    session.add(withdrawal)
    session.add(
        SecurityAuditLog(
            actor_user_id=admin.id,
            action="PAYOUT_REVIEWED",
            target_user_id=profile.user_id if profile else None,
            severity="WARN" if decision == "REJECTED" else "INFO",
            details=f"Retiro {withdrawal.withdrawal_folio} ({finance.lempiras(session, withdrawal.amount_usd)}): {previous} -> {decision}.",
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

    result = finance.settle_presale(session, campaign, admin.id)
    session.commit()
    session.refresh(campaign)
    return {**result, "campaign": campaign}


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

    new_status = _choice(payload.moderation_status, MODERATION_STATUSES, "Estado editorial")
    reason = _text(payload.reason, "El motivo del cambio", 500)
    if payload.title is not None:
        work.title = _text(payload.title, "El título", 150)
    if payload.category_id is not None:
        category = session.get(Category, payload.category_id)
        if not category or not category.is_active:
            _bad("La categoría no existe o está desactivada.")
        work.category_id = category.id
    if payload.age_rating is not None:
        rating = (payload.age_rating or "").strip().upper()
        if rating not in AGE_RATINGS:
            _bad("Clasificación no válida: usa ATP, PLUS_13 o PLUS_16 (+18 / NSFW está prohibido en MangaLa).")
        work.age_rating = rating

    prev_status = work.moderation_status
    work.moderation_status = new_status
    if new_status == "PUBLISHED" and not work.published_at:
        work.published_at = datetime.utcnow()

    session.add(work)
    mod_log = EditorialModerationLog(
        admin_user_id=admin.id,
        target_type="WORK",
        work_id=work.id,
        previous_status=prev_status,
        new_status=new_status,
        reason=reason,
    )
    session.add(mod_log)
    _audit(session, admin, "WORK_MODERATION_CHANGED",
           f"Obra '{work.title}' (#{work.id}): {prev_status} -> {new_status}. Motivo: {reason}")
    session.commit()
    session.refresh(work)
    session.refresh(mod_log)
    return {"status": "ok", "work": work, "log": mod_log}


@router.post("/categories")
def create_official_category(
    payload: CategoryCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Crea una nueva categoría/género oficial en la tabla normalizada `categories`."""
    name = _text(payload.name, "El nombre de la categoría", 60, min_len=2)
    description = (payload.description or "").strip()
    if len(description) > 300:
        _bad("La descripción admite hasta 300 caracteres.")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not slug:
        _bad("El nombre de la categoría debe incluir letras o números.")
    existing = session.exec(select(Category).where(Category.slug == slug)).first()
    if existing:
        _bad("La categoría ya existe.", status.HTTP_409_CONFLICT)

    category = Category(
        slug=slug,
        name=name,
        description=description,
        sort_order=max(0, min(int(payload.sort_order), 999)),
        is_active=True,
    )
    session.add(category)
    _audit(session, admin, "CATEGORY_CREATED", f"Categoría oficial '{name}' creada desde Moderación.")
    session.commit()
    session.refresh(category)
    return {"status": "created", "category": category}


@router.post("/tags")
def create_official_tag(
    payload: TagCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2: Crea un nuevo #Tag oficial en la tabla `tags` (o reactiva uno existente con el mismo nombre)."""
    raw = (payload.slug or "").strip()
    slug = raw if raw.startswith("#") else f"#{raw}"
    if not TAG_RE.match(slug):
        _bad("El #Tag debe tener de 2 a 40 letras, números o guiones, sin espacios (ej. #FolcloreCA).")
    display_name = _text(payload.display_name, "El nombre visible del #Tag", 40)
    tag_type = _choice(payload.tag_type, TAG_TYPES, "Tipo de #Tag")

    existing = session.exec(select(Tag).where(func.lower(Tag.slug) == slug.lower())).first()
    if existing:
        existing.is_active = True
        existing.display_name = display_name
        existing.tag_type = tag_type
        session.add(existing)
        session.commit()
        session.refresh(existing)
        return {"status": "updated", "tag": existing}

    tag = Tag(
        slug=slug,
        display_name=display_name,
        tag_type=tag_type,
        is_active=True,
    )
    session.add(tag)
    _audit(session, admin, "TAG_CREATED", f"#Tag oficial {slug} ({tag_type}) creado desde Moderación.")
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


# ------------------------------------------------------------------------------
# SA2 (HU-35) — Cola de reportes de la comunidad
# ------------------------------------------------------------------------------
REPORT_REASON_LABELS = {
    "SPOILER_SIN_MARCAR": "Spoiler sin marcar",
    "ACOSO": "Acoso u ofensas",
    "PLAGIO": "Plagio",
    "CONTENIDO_PROHIBIDO": "Contenido prohibido (+18 / NSFW)",
    "OTRO": "Otro motivo",
}
REPORT_TARGET_LABELS = {
    "REVIEW": "Reseña",
    "PAGE_COMMENT": "Comentario en página",
    "WORK": "Obra",
    "CURATED_LIST": "Lista curada",
}


def _report_target(session: Session, target_type: str, target_id: int) -> Dict[str, Any]:
    """Vista previa del contenido reportado para decidir sin salir de SA2."""
    def handle(user_id: Optional[int]) -> Optional[str]:
        user = session.get(User, user_id) if user_id else None
        return f"@{user.username}" if user else None

    if target_type == "REVIEW":
        vote = session.get(TournamentVote, target_id)
        if vote:
            work = session.get(Work, vote.work_id)
            return {"exists": True, "text": vote.review_text, "author": handle(vote.user_id),
                    "author_user_id": vote.user_id, "work_title": work.title if work else None,
                    "context": f"{vote.stars:g} estrellas", "has_spoilers": vote.has_spoilers,
                    "is_hidden": vote.is_hidden_by_admin}
    elif target_type == "PAGE_COMMENT":
        comment = session.get(PageComment, target_id)
        if comment:
            chapter = session.get(Chapter, comment.chapter_id)
            work = session.get(Work, chapter.work_id) if chapter else None
            context = f"Cap. {chapter.chapter_number}, página {comment.page_number}" if chapter else None
            return {"exists": True, "text": comment.text, "author": handle(comment.user_id),
                    "author_user_id": comment.user_id, "work_title": work.title if work else None,
                    "context": context, "has_spoilers": comment.has_spoilers,
                    "is_hidden": comment.is_hidden_by_admin}
    elif target_type == "WORK":
        work = session.get(Work, target_id)
        if work:
            profile = session.get(MangalaProfile, work.author_profile_id)
            return {"exists": True, "text": work.synopsis, "author": profile.pen_name if profile else None,
                    "author_user_id": profile.user_id if profile else None, "work_title": work.title,
                    "context": f"Estado editorial: {work.moderation_status}", "has_spoilers": False,
                    "is_hidden": work.moderation_status != "PUBLISHED"}
    elif target_type == "CURATED_LIST":
        curated = session.get(CuratedList, target_id)
        if curated:
            text = f"{curated.title}. {curated.description}".strip().rstrip(".")
            return {"exists": True, "text": text, "author": handle(curated.owner_user_id),
                    "author_user_id": curated.owner_user_id, "work_title": None,
                    "context": "Lista pública" if curated.is_public else "Lista privada",
                    "has_spoilers": False, "is_hidden": not curated.is_public}
    return {"exists": False, "text": "", "author": None, "author_user_id": None, "work_title": None,
            "context": "El contenido ya no existe.", "has_spoilers": False, "is_hidden": True}


def _hide_report_target(session: Session, admin: User, report: ContentReport, note: str) -> str:
    """Oculta el contenido reportado. Devuelve una frase para la bitácora."""
    if report.target_type == "REVIEW":
        vote = session.get(TournamentVote, report.target_id)
        if vote:
            vote.is_hidden_by_admin = True
            session.add(vote)
            return "reseña oculta"
    elif report.target_type == "PAGE_COMMENT":
        comment = session.get(PageComment, report.target_id)
        if comment:
            comment.is_hidden_by_admin = True
            session.add(comment)
            return "comentario oculto"
    elif report.target_type == "WORK":
        work = session.get(Work, report.target_id)
        if work:
            previous = work.moderation_status
            work.moderation_status = "SUSPENDED"
            session.add(work)
            session.add(EditorialModerationLog(
                admin_user_id=admin.id, target_type="WORK", work_id=work.id, previous_status=previous,
                new_status="SUSPENDED", reason=f"Reporte #{report.id}: {note}",
            ))
            return f"obra '{work.title}' suspendida ({previous} -> SUSPENDED)"
    elif report.target_type == "CURATED_LIST":
        curated = session.get(CuratedList, report.target_id)
        if curated:
            curated.is_public = False
            session.add(curated)
            return "lista curada pasada a privada"
    return "el contenido ya no existía"


@router.get("/reports")
def list_content_reports(
    report_status: str = Query("OPEN", alias="status"),
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA2 (HU-35): cola de reportes. status=OPEN (por defecto, los más antiguos primero), RESOLVED o ALL."""
    wanted = _choice(report_status, ("OPEN", "RESOLVED", "ALL"), "Filtro de estado")
    query = select(ContentReport)
    if wanted == "OPEN":
        query = query.where(ContentReport.status == "OPEN").order_by(ContentReport.created_at, ContentReport.id)
    else:
        if wanted == "RESOLVED":
            query = query.where(ContentReport.status != "OPEN")
        query = query.order_by(ContentReport.created_at.desc(), ContentReport.id.desc()).limit(100)
    reports = session.exec(query).all()

    open_by_target: Dict[tuple, int] = {}
    for target_type, target_id, count in session.exec(
        select(ContentReport.target_type, ContentReport.target_id, func.count(ContentReport.id))
        .where(ContentReport.status == "OPEN")
        .group_by(ContentReport.target_type, ContentReport.target_id)
    ).all():
        open_by_target[(target_type, target_id)] = count

    rows = []
    for report in reports:
        reporter = session.get(User, report.reporter_user_id)
        resolver = session.get(User, report.resolved_by_admin_id) if report.resolved_by_admin_id else None
        rows.append({
            "report": report,
            "reason_label": REPORT_REASON_LABELS.get(report.reason, report.reason),
            "target_label": REPORT_TARGET_LABELS.get(report.target_type, report.target_type),
            "reporter": f"@{reporter.username}" if reporter else None,
            "resolved_by": f"@{resolver.username}" if resolver else None,
            "open_reports_same_target": open_by_target.get((report.target_type, report.target_id), 0),
            "target": _report_target(session, report.target_type, report.target_id),
        })
    open_count = session.exec(select(func.count(ContentReport.id)).where(ContentReport.status == "OPEN")).one()
    return {"reports": rows, "open_count": int(open_count), "reasons": REPORT_REASON_LABELS}


@router.post("/reports/{report_id}/resolve")
def resolve_content_report(
    report_id: int,
    payload: ReportResolveRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA2 (HU-35): decide un reporte. HIDE oculta el contenido (reseña o comentario ocultos, obra SUSPENDED,
    lista privada); KEEP lo deja como está. Cierra también los demás reportes abiertos del mismo contenido.
    """
    decision = _choice(payload.decision, ("HIDE", "KEEP"), "Decisión")
    note = _text(payload.note, "El motivo de la decisión", 300, min_len=5)
    report = session.exec(
        select(ContentReport).where(ContentReport.id == report_id).with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Reporte no encontrado.")
    if report.status != "OPEN":
        _bad(f"Este reporte ya fue resuelto ({report.status}).", status.HTTP_409_CONFLICT)

    outcome = _hide_report_target(session, admin, report, note) if decision == "HIDE" else "contenido sin cambios"
    new_status = "RESOLVED_HIDDEN" if decision == "HIDE" else "RESOLVED_KEPT"
    now = datetime.utcnow()
    same_target = session.exec(
        select(ContentReport).where(
            ContentReport.target_type == report.target_type,
            ContentReport.target_id == report.target_id,
            ContentReport.status == "OPEN",
        )
    ).all()
    for item in same_target:
        item.status = new_status
        item.resolved_by_admin_id = admin.id
        item.resolved_at = now
        item.resolution_note = note
        session.add(item)

    target_label = REPORT_TARGET_LABELS.get(report.target_type, report.target_type).lower()
    _audit(session, admin, "CONTENT_REPORT_RESOLVED",
           f"Reporte #{report.id} ({target_label} #{report.target_id}, {report.reason}): {decision}, {outcome}. "
           f"Reportes cerrados: {len(same_target)}. Motivo: {note}",
           severity="WARN" if decision == "HIDE" else "INFO")
    session.commit()
    session.refresh(report)
    return {"status": "resolved", "decision": decision, "outcome": outcome,
            "closed_reports": len(same_target), "report": report}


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
        quarantine_pending = session.exec(
            select(func.count(TournamentVote.id)).where(
                TournamentVote.tournament_id == ed.id,
                TournamentVote.is_quarantined == True,  # noqa: E712
                TournamentVote.is_hidden_by_admin == False,  # noqa: E712
            )
        ).one()
        result.append(
            {
                "tournament": ed,
                "enrollments": enriched_enrollments,
                "quarantine_pending": quarantine_pending,
            }
        )
    return result


# ------------------------------------------------------------------------------
# SA3 (HU-36): votos en cuarentena
#
# Contrato con la detección antifraude (HU-23, Dev 2): un voto sospechoso se guarda con
# is_quarantined=True y NO suma a los contadores (works.verified_votes_count ni la inscripción).
# Aquí el SuperAdmin lo acepta (suma igual que un voto normal) o lo rechaza (no cuenta y su reseña se oculta).
# ------------------------------------------------------------------------------
class QuarantineReviewRequest(BaseModel):
    decision: str  # ACCEPT | REJECT
    reason: str = ""


@router.get("/tournaments/{tournament_id}/quarantine")
def list_quarantined_votes(
    tournament_id: int,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA3 (HU-36): votos en cuarentena de una edición, con el contexto para decidir (IP, huella, ráfaga)."""
    tournament = session.get(TournamentEdition, tournament_id)
    if not tournament:
        raise HTTPException(status_code=404, detail="Torneo no encontrado.")
    votes = session.exec(
        select(TournamentVote)
        .where(TournamentVote.tournament_id == tournament.id, TournamentVote.is_quarantined == True)  # noqa: E712
        .order_by(TournamentVote.created_at.desc())
    ).all()
    rows = []
    for vote in votes:
        voter = session.get(User, vote.user_id)
        work = session.get(Work, vote.work_id)
        chapter = session.get(Chapter, vote.chapter_id)
        same_ip = 0
        if vote.ip_address:
            same_ip = session.exec(
                select(func.count(TournamentVote.id)).where(
                    TournamentVote.tournament_id == tournament.id, TournamentVote.ip_address == vote.ip_address
                )
            ).one()
        rows.append(
            {
                "vote_id": vote.id,
                "status": "REJECTED" if vote.is_hidden_by_admin else "PENDING",
                "reason": vote.quarantine_reason,
                "voter": voter.username if voter else None,
                "voter_created_at": voter.created_at if voter else None,
                "work_id": vote.work_id,
                "work_title": work.title if work else None,
                "chapter_number": chapter.chapter_number if chapter else None,
                "stars": vote.stars,
                "review_text": vote.review_text,
                "ip_address": vote.ip_address,
                "device_fingerprint": vote.device_fingerprint,
                "votes_from_same_ip": same_ip,
                "views_at_vote": vote.views_at_vote,
                "created_at": vote.created_at,
            }
        )
    return {
        "tournament": {"id": tournament.id, "name": tournament.name, "status": tournament.status},
        "pending": sum(1 for r in rows if r["status"] == "PENDING"),
        "votes": rows,
    }


@router.post("/votes/{vote_id}/quarantine")
def review_quarantined_vote(
    vote_id: int,
    payload: QuarantineReviewRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA3 (HU-36): decide un voto en cuarentena. ACCEPT → cuenta como voto verificado (suma a la obra y a la
    inscripción del torneo). REJECT → no cuenta y su reseña queda oculta. Solo mientras el torneo no haya cerrado.
    """
    vote = session.exec(
        select(TournamentVote).where(TournamentVote.id == vote_id).with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if not vote:
        raise HTTPException(status_code=404, detail="Voto no encontrado.")
    if not vote.is_quarantined:
        _bad("Este voto no está en cuarentena.", status.HTTP_409_CONFLICT)
    if vote.is_hidden_by_admin:
        _bad("Este voto ya fue rechazado.", status.HTTP_409_CONFLICT)
    tournament = session.get(TournamentEdition, vote.tournament_id) if vote.tournament_id else None
    if tournament and tournament.status in ("CLOSED", "CANCELLED"):
        _bad("El torneo ya cerró: sus votos ya no se pueden revisar.", status.HTTP_409_CONFLICT)
    decision = _choice(payload.decision, ("ACCEPT", "REJECT"), "La decisión")
    reason = _text(payload.reason, "El motivo", 300)
    voter = session.get(User, vote.user_id)
    work = session.exec(select(Work).where(Work.id == vote.work_id).with_for_update()).one()

    if decision == "ACCEPT":
        vote.is_quarantined = False
        work.verified_votes_count += 1
        session.add(work)
        if tournament:
            enrollment = session.exec(
                select(TournamentEnrollment).where(
                    TournamentEnrollment.tournament_id == tournament.id,
                    TournamentEnrollment.work_id == work.id,
                ).with_for_update()
            ).first()
            if enrollment:
                torneo.sumar_voto(enrollment, vote.stars)
                session.add(enrollment)
                session.flush()
                torneo.actualizar_puntajes(session, tournament)
        action, severity, verb = "VOTE_QUARANTINE_ACCEPTED", "INFO", "aceptado"
    else:
        vote.is_hidden_by_admin = True
        action, severity, verb = "VOTE_QUARANTINE_REJECTED", "WARN", "rechazado"
    session.add(vote)
    _audit(session, admin, action,
           f"Voto #{vote.id} de @{voter.username if voter else '?'} por '{work.title}' {verb} tras la cuarentena. "
           f"Motivo: {reason}", target_user_id=vote.user_id, severity=severity)
    session.commit()
    return {"status": "accepted" if decision == "ACCEPT" else "rejected", "vote_id": vote.id,
            "work_verified_votes": work.verified_votes_count}


@router.post("/tournaments")
def create_tournament_edition(
    payload: TournamentCreateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA3: Crea un nuevo Concurso / Torneo Mensual con fechas de inicio/cierre, congelamiento de género y umbrales Proof-of-Read."""
    name = _text(payload.name, "El nombre del torneo", 120, min_len=3)
    league = _choice(payload.league, LEAGUES, "Liga")
    tournament_format = _choice(payload.format, TOURNAMENT_FORMATS, "Formato")
    prize = _text(payload.prize_description, "La descripción del premio", 300)
    starts_at = _naive_utc(payload.starts_at)
    ends_at = _naive_utc(payload.ends_at)
    freeze_at = _naive_utc(payload.genre_freeze_at)
    now = datetime.utcnow()

    if not (starts_at < freeze_at < ends_at):
        _bad("Las fechas deben ir en orden: inicio, congelación de género y cierre.")
    if ends_at <= now:
        _bad("El cierre del torneo debe ser una fecha futura.")
    days = (ends_at - starts_at).total_seconds() / 86400
    if days < TOURNAMENT_MIN_DAYS or days > TOURNAMENT_MAX_DAYS:
        _bad(f"Un torneo dura entre {TOURNAMENT_MIN_DAYS} y {TOURNAMENT_MAX_DAYS} días (este dura {days:.0f}).")
    if not 50 <= payload.proof_min_scroll_pct <= 100:
        _bad("Proof-of-Read: el recorrido mínimo debe estar entre 50 % y 100 %.")
    if not 10 <= payload.proof_min_seconds <= 600:
        _bad("Proof-of-Read: el tiempo mínimo de lectura debe estar entre 10 y 600 segundos.")
    if not 1 <= payload.min_verified_readers <= 100000:
        _bad("El mínimo de lectores verificados debe estar entre 1 y 100 000.")
    if not 10 <= payload.presale_goal_copies <= 10000:
        _bad("La meta de la preventa física debe estar entre 10 y 10 000 copias.")

    base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "torneo"
    slug, n = base_slug, 2
    while session.exec(select(TournamentEdition).where(TournamentEdition.slug == slug)).first():
        slug, n = f"{base_slug}-{n}", n + 1

    edition = TournamentEdition(
        name=name,
        slug=slug,
        league=league,
        format=tournament_format,
        starts_at=starts_at,
        ends_at=ends_at,
        genre_freeze_at=freeze_at,
        status="SCHEDULED" if starts_at > now else "ACTIVE",
        min_verified_readers=payload.min_verified_readers,
        proof_min_scroll_pct=payload.proof_min_scroll_pct,
        proof_min_seconds=payload.proof_min_seconds,
        presale_goal_copies=payload.presale_goal_copies,
        prize_description=prize,
        created_by_admin_id=admin.id,
    )
    session.add(edition)
    _audit(session, admin, "TOURNAMENT_CREATED",
           f"Torneo '{edition.name}' ({edition.league}) creado con Proof-of-Read >={edition.proof_min_scroll_pct}% "
           f"y >={edition.proof_min_seconds}s.")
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
    """
    SA3 (HU-36): certifica la obra ganadora y abre su preventa física en Balam Escrow.
    La obra debe estar inscrita en ese torneo, publicada, sin descalificar y con el mínimo de lectores
    verificados. La preventa arranca en 0 copias reservadas (las suma cada compra real).
    """
    tournament = session.exec(
        select(TournamentEdition).where(TournamentEdition.id == tournament_id).with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if not tournament:
        raise HTTPException(status_code=404, detail="Torneo no encontrado.")
    if tournament.winner_work_id:
        _bad("Este torneo ya tiene un ganador certificado.", status.HTTP_409_CONFLICT)
    if tournament.status in ("CLOSED", "CANCELLED"):
        _bad(f"El torneo está {tournament.status}: ya no se puede certificar un ganador.", status.HTTP_409_CONFLICT)

    now = datetime.utcnow()
    early = tournament.ends_at > now
    if early and not payload.force_early_close:
        _bad(f"El torneo cierra el {tournament.ends_at:%d/%m/%Y}. Para certificar antes, confirma el cierre anticipado.",
             status.HTTP_409_CONFLICT)

    enrollment = session.exec(
        select(TournamentEnrollment).where(
            TournamentEnrollment.tournament_id == tournament.id,
            TournamentEnrollment.work_id == payload.winner_work_id,
        )
    ).first()
    if not enrollment:
        _bad("Esa obra no está inscrita en este torneo.")
    if enrollment.is_disqualified:
        _bad("La obra fue descalificada de este torneo: no puede ganar.")
    if enrollment.verified_readers < tournament.min_verified_readers:
        _bad(f"La obra tiene {enrollment.verified_readers} lectores verificados; el mínimo del torneo es "
             f"{tournament.min_verified_readers}.")
    work = session.get(Work, payload.winner_work_id)
    if not work or work.moderation_status != "PUBLISHED":
        _bad("Solo una obra publicada puede ser certificada como ganadora.")

    edition_title = _text(payload.edition_title, "El título de la edición física", 150)
    unit_price = payload.unit_price_usd if payload.unit_price_usd is not None else finance.config(session, "PRESALE_UNIT_USD")
    if not 1 <= unit_price <= 200:
        _bad(f"El precio por copia debe estar entre {finance.lempiras(session, 1)} y {finance.lempiras(session, 200)}.")

    tournament.winner_work_id = work.id
    tournament.status = "CLOSED"
    enrollment.is_winner = True
    work.is_tournament_winner = True
    session.add_all([tournament, enrollment, work])
    # Top 3 con su posición final + insignias "Cazatalentos Oficial de [Obra]" (HU-07.2, DoD-4).
    session.flush()
    torneo.actualizar_puntajes(session, tournament)
    cazatalentos = torneo.otorgar_cazatalentos(session, tournament)

    presale = session.exec(select(PresaleCampaign).where(PresaleCampaign.work_id == work.id)).first()
    presale_existing = presale is not None
    if not presale:
        presale = PresaleCampaign(
            work_id=work.id,
            tournament_id=tournament.id,
            edition_title=f"{edition_title} — {work.title}",
            unit_price_usd=round(float(unit_price), 2),
            goal_copies=tournament.presale_goal_copies,
            reserved_copies=0,
            escrow_status="COLLECTING_IN_ESCROW",
            closes_at=now + timedelta(days=PRESALE_CAMPAIGN_DAYS),
        )
        session.add(presale)

    _audit(session, admin, "TOURNAMENT_WINNER_CERTIFIED",
           f"Obra '{work.title}' certificada ganadora del torneo '{tournament.name}'"
           + (" ANTES del cierre programado" if early else "")
           + (". Ya tenía preventa abierta." if presale_existing else ". Preventa física abierta.")
           + f" Insignias Cazatalentos entregadas: {cazatalentos}.",
           severity="WARN" if early else "INFO")
    session.commit()
    session.refresh(tournament)
    session.refresh(presale)
    return {"status": "winner_declared", "tournament": tournament, "work": work, "presale": presale,
            "presale_existing": presale_existing, "early_close": early, "cazatalentos_awarded": cazatalentos}


@router.put("/tournaments/{tournament_id}/enrollments/{work_id}")
def review_tournament_enrollment(
    tournament_id: int,
    work_id: int,
    payload: EnrollmentReviewRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA3 (HU-36): el SuperAdmin asigna la evaluación editorial (0–100, el 10 % del puntaje oficial
    40/35/15/10 que calcula Dev 2) y puede descalificar o reincorporar una obra, siempre con motivo.
    No se permite después de certificar al ganador (el torneo ya está cerrado).
    """
    tournament = session.get(TournamentEdition, tournament_id)
    if not tournament:
        raise HTTPException(status_code=404, detail="Torneo no encontrado.")
    if tournament.status in ("CLOSED", "CANCELLED"):
        _bad(f"El torneo está {tournament.status}: sus puntajes ya no se pueden cambiar.", status.HTTP_409_CONFLICT)
    enrollment = session.exec(
        select(TournamentEnrollment).where(
            TournamentEnrollment.tournament_id == tournament.id, TournamentEnrollment.work_id == work_id
        ).with_for_update().execution_options(populate_existing=True)
    ).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Esa obra no está inscrita en este torneo.")
    if payload.editorial_score is None and payload.disqualified is None:
        _bad("Indica la evaluación editorial o si la obra queda descalificada.")
    reason = _text(payload.reason, "El motivo", 300, min_len=5)

    changes = []
    if payload.editorial_score is not None:
        score = round(float(payload.editorial_score), 1)
        if not 0 <= score <= 100:
            _bad("La evaluación editorial va de 0 a 100.")
        if score != enrollment.editorial_score:
            changes.append(f"evaluación editorial {enrollment.editorial_score:g} -> {score:g}")
            enrollment.editorial_score = score
    if payload.disqualified is not None and payload.disqualified != enrollment.is_disqualified:
        changes.append("descalificada" if payload.disqualified else "reincorporada")
        enrollment.is_disqualified = payload.disqualified
    if not changes:
        _bad("No hay cambios que guardar.", status.HTTP_409_CONFLICT)

    work = session.get(Work, work_id)
    session.add(enrollment)
    session.flush()
    torneo.actualizar_puntajes(session, tournament)  # el puntaje oficial se actualiza al instante
    _audit(session, admin, "TOURNAMENT_ENROLLMENT_REVIEWED",
           f"Torneo '{tournament.name}', obra '{work.title if work else work_id}': {', '.join(changes)}. Motivo: {reason}",
           severity="WARN" if enrollment.is_disqualified else "INFO")
    session.commit()
    session.refresh(enrollment)
    return {"status": "updated", "enrollment": enrollment}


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
            details=f"Paquete {pkg.code}: {pkg.base_tokens}+{pkg.bonus_tokens} Tokens a {finance.lempiras(session, pkg.price_usd)} -> "
                    f"{payload.base_tokens}+{payload.bonus_tokens} Tokens a {finance.lempiras(session, payload.price_usd)}.",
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
        select(SecurityAuditLog).order_by(SecurityAuditLog.id.desc()).limit(25)
    ).all()

    enriched_users = []
    for u in users:
        profile = session.exec(
            select(MangalaProfile).where(MangalaProfile.user_id == u.id)
        ).first()
        works_count = (
            session.exec(select(func.count(Work.id)).where(Work.author_profile_id == profile.id)).one()
            if profile
            else 0
        )
        enriched_users.append(
            {
                "user": u,
                "mangala_profile": profile,
                "works_count": int(works_count),
                # La consola oculta las acciones donde el backend respondería 400/403 (auto-protección).
                "is_self": u.id == admin.id,
                "is_protected": u.id == admin.id or u.role == "SUPERADMIN",
            }
        )

    return {
        "users": enriched_users,
        "security_audit_logs": audit_logs,
    }


@router.post("/users")
def admin_create_user(
    payload: AdminCreateUserRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA5: crea una cuenta de lector o de SuperAdmin con las mismas reglas que el registro (W2/M1).
    Las cuentas Mangala no se crean aquí: la persona activa su Estudio en W2 verificando su teléfono
    con código y registrando su cuenta bancaria; después el SuperAdmin aprueba su KYC.
    """
    username = (payload.username or "").strip().lstrip("@")
    if not USERNAME_RE.match(username):
        _bad("El usuario debe tener de 3 a 30 letras, números o guion bajo, sin espacios.")
    email = str(payload.email).strip().lower()
    validate_password(payload.password, username)
    full_name = _text(payload.full_name, "El nombre completo", 80)
    role = (payload.role or "").strip().upper()
    if role == "MANGALA":
        _bad("Las cuentas Mangala se activan desde el Web Studio por la propia persona (teléfono con código y cuenta "
             "bancaria). Créala como lector y pídele que active su Estudio.")
    role = _choice(role, ("READER", "SUPERADMIN"), "Rol")

    today = date.today()
    birth = payload.birth_date
    if birth >= today:
        _bad("La fecha de nacimiento no puede ser hoy ni en el futuro.")
    age = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    if age > 120:
        _bad("Revisa la fecha de nacimiento.")
    if age < MIN_AGE:
        _bad(f"La persona debe tener al menos {MIN_AGE} años para tener cuenta en MangaLa.")
    if role == "SUPERADMIN" and age < 18:
        _bad("Una cuenta SUPERADMIN debe ser de una persona mayor de edad.")

    country_code = (payload.country_code or "").strip().upper()
    if not session.get(Country, country_code):
        _bad("País no disponible. Elige uno de Centroamérica.")
    if not 0 <= payload.token_balance <= ADMIN_GRANT_MAX_TOKENS:
        _bad(f"Los Tokens iniciales deben estar entre 0 y {ADMIN_GRANT_MAX_TOKENS}.")

    existing = session.exec(
        select(User).where((func.lower(User.username) == username.lower()) | (func.lower(User.email) == email))
    ).first()
    if existing:
        _bad("El usuario o correo electrónico ya existe.", status.HTTP_409_CONFLICT)

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        full_name=full_name,
        birth_date=birth,
        is_over_16=calculate_is_over_16(birth),
        country_code=country_code,
        role=role,
        status="ACTIVE",
        token_balance=0,
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        _bad("El usuario o correo electrónico ya existe.", status.HTTP_409_CONFLICT)

    if payload.token_balance > 0:
        # Los Tokens tienen valor: quedan en el libro de Tokens como regalo del SuperAdmin.
        finance.add_tokens(session, user, payload.token_balance, tx_type="ADMIN_GRANT",
                           description=f"Tokens iniciales asignados por @{admin.username} desde Seguridad y Usuarios")
    _audit(session, admin, "USER_CREATED",
           f"SuperAdmin creó la cuenta @{user.username} con rol {user.role}"
           + (f" y {payload.token_balance} Tokens iniciales." if payload.token_balance else "."),
           target_user_id=user.id, severity="CRITICAL" if role == "SUPERADMIN" else "INFO")
    session.commit()
    session.refresh(user)
    return {"status": "created", "user": user}


@router.put("/users/{user_id}/status")
def admin_update_user_security_status(
    user_id: int,
    payload: UserStatusUpdateRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5: suspende o reactiva una cuenta (lector o autor) y, si se indica, cambia su rol."""
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    _guard_target(admin, user, "suspender ni cambiar el rol de")
    new_status = (payload.status or "").strip().upper()
    if new_status == "DELETED":
        _bad("Para dar de baja una cuenta usa la acción Borrar.")
    new_status = _choice(new_status, ("ACTIVE", "SUSPENDED"), "Estado")
    reason = _text(payload.reason, "El motivo", 300)

    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first()
    new_role = user.role
    if payload.role is not None and payload.role.strip().upper() != user.role:
        new_role = _choice(payload.role, ("READER", "MANGALA", "SUPERADMIN"), "Rol")
        if new_role == "MANGALA" and not profile:
            _bad("Esta cuenta no tiene perfil Mangala: la persona debe activarlo desde el Web Studio.")
        if new_role == "READER" and profile:
            _bad("Esta cuenta tiene perfil Mangala (obras y ganancias): suspéndela en lugar de quitarle el rol.")

    previous_status, previous_role = user.status, user.role
    if previous_status == new_status and previous_role == new_role:
        _bad(f"La cuenta @{user.username} ya está {new_status} con rol {new_role}.", status.HTTP_409_CONFLICT)

    user.status = new_status
    user.role = new_role
    if new_status == "ACTIVE":
        user.deleted_at = None
    session.add(user)

    changes = []
    if previous_status != new_status:
        changes.append(f"estado {previous_status} -> {new_status}")
    if previous_role != new_role:
        changes.append(f"rol {previous_role} -> {new_role}")
    if previous_role != new_role:
        action = "ROLE_CHANGED"
    else:
        action = "USER_SUSPENDED" if new_status == "SUSPENDED" else "USER_REACTIVATED"
    severity = "CRITICAL" if new_role == "SUPERADMIN" else ("WARN" if new_status != "ACTIVE" else "INFO")
    _audit(session, admin, action, f"Cuenta @{user.username}: {', '.join(changes)}. Motivo: {reason}",
           target_user_id=user.id, severity=severity)
    session.commit()
    session.refresh(user)
    return {"status": "updated", "user": user, "mangala_profile": profile}


def _kyc_checklist(profile: MangalaProfile) -> Dict[str, Any]:
    """Lo que el SuperAdmin revisa antes de aprobar el KYC (HU-38). Nunca expone el número completo."""
    phone = profile.phone_sms_verified or ""
    missing = []
    if not profile.phone_verified_at:
        missing.append("teléfono verificado con código")
    bank_ok = bool((profile.bank_name or "").strip()) and profile.bank_account_masked not in ("", "****-0000")
    if not bank_ok:
        missing.append("cuenta bancaria registrada")
    if not profile.sworn_originality:
        missing.append("declaración jurada de originalidad")
    return {
        "phone_verified": profile.phone_verified_at is not None,
        "phone_masked": f"****{phone[-4:]}" if phone else None,
        "phone_verified_at": profile.phone_verified_at,
        "bank_registered": bank_ok,
        "bank_name": profile.bank_name,
        "bank_account_masked": profile.bank_account_masked,
        "bank_currency": profile.bank_currency,
        "sworn_originality": profile.sworn_originality,
        "missing": missing,
    }


@router.get("/kyc")
def list_kyc_queue(
    kyc_status: str = Query("PENDING", alias="status"),
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """SA5 (HU-38): perfiles Mangala por estado KYC (PENDING por defecto, los más antiguos primero)."""
    wanted = _choice(kyc_status, ("PENDING", "VERIFIED", "REJECTED", "ALL"), "Filtro KYC")
    query = select(MangalaProfile).order_by(MangalaProfile.created_at, MangalaProfile.id)
    if wanted != "ALL":
        query = query.where(MangalaProfile.verification_status == wanted)
    rows = []
    for profile in session.exec(query).all():
        user = session.get(User, profile.user_id)
        reviewer = session.get(User, profile.verified_by_admin_id) if profile.verified_by_admin_id else None
        checklist = _kyc_checklist(profile)
        works_count = session.exec(select(func.count(Work.id)).where(Work.author_profile_id == profile.id)).one()
        rows.append({
            "user_id": profile.user_id,
            "username": user.username if user else None,
            "email": user.email if user else None,
            "user_status": user.status if user else None,
            "country_code": user.country_code if user else None,
            "pen_name": profile.pen_name,
            "display_name": profile.display_name,
            "creator_role": profile.creator_role,
            "verification_status": profile.verification_status,
            "kyc_review_note": profile.kyc_review_note,
            "reviewed_by": f"@{reviewer.username}" if reviewer else None,
            "reviewed_at": profile.verified_at,
            "activated_at": profile.created_at,
            "works_count": int(works_count),
            "checklist": checklist,
            "can_verify": not checklist["missing"] and (user is not None and user.status == "ACTIVE")
            and profile.user_id != admin.id,
        })
    return {"profiles": rows}


@router.post("/users/{user_id}/kyc")
def decide_mangala_kyc(
    user_id: int,
    payload: KycDecisionRequest,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA5 (HU-38): aprueba (VERIFIED) o rechaza (REJECTED) el KYC de un Mangala. Para aprobar se exige
    teléfono verificado con código, cuenta bancaria y declaración jurada; al rechazar, el motivo es
    obligatorio porque el autor lo ve en W2P y W6 para corregirlo. Sin KYC verificado no hay retiros.
    """
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    if user.id == admin.id:
        _bad("No puedes decidir tu propio KYC: lo revisa otro SuperAdmin.")
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == user.id).with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Esta cuenta no tiene perfil Mangala.")

    decision = _choice(payload.decision, ("VERIFIED", "REJECTED"), "Decisión KYC")
    note = (payload.note or "").strip()
    if len(note) > 300:
        _bad("El motivo admite hasta 300 caracteres.")
    if profile.verification_status == decision:
        _bad(f"El KYC de {profile.pen_name} ya está {decision}.", status.HTTP_409_CONFLICT)
    if decision == "VERIFIED":
        if user.status != "ACTIVE":
            _bad(f"La cuenta está {user.status}: reactívala antes de aprobar su KYC.")
        missing = _kyc_checklist(profile)["missing"]
        if missing:
            _bad(f"No se puede aprobar el KYC: falta {', '.join(missing)}.")
    elif len(note) < 10:
        _bad("Explica el motivo del rechazo (mínimo 10 caracteres): el autor lo verá para corregirlo.")

    previous = profile.verification_status
    profile.verification_status = decision
    profile.verified_by_admin_id = admin.id
    profile.verified_at = datetime.utcnow()
    profile.kyc_review_note = note or None
    session.add(profile)
    _audit(session, admin, "MANGALA_KYC_VERIFIED" if decision == "VERIFIED" else "MANGALA_KYC_REJECTED",
           f"KYC de {profile.pen_name}: {previous} -> {decision}." + (f" Motivo: {note}" if note else ""),
           target_user_id=user.id, severity="INFO" if decision == "VERIFIED" else "WARN")
    session.commit()
    session.refresh(profile)
    return {"status": "updated", "mangala_profile": profile}


def _temporary_password() -> str:
    """Contraseña temporal legible que cumple las reglas (letras y números): MangaLa-xxxxxx-1234."""
    return f"MangaLa-{secrets.token_hex(3)}-{secrets.randbelow(9000) + 1000}"


@router.post("/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: int,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """
    SA5 (HU-03 / HU-38): restablece la contraseña de un lector o autor que no puede entrar. Genera una
    contraseña temporal que se muestra UNA sola vez al SuperAdmin (entrégala en privado), cierra todas las
    sesiones de esa cuenta y la obliga a elegir su propia contraseña al entrar. Las cuentas SuperAdmin
    están protegidas: cada SuperAdmin cambia la suya con su sesión.
    """
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")
    _guard_target(admin, user, "restablecer la contraseña de")
    if user.status == "DELETED":
        _bad(f"La cuenta @{user.username} está dada de baja.", status.HTTP_409_CONFLICT)

    temporary = _temporary_password()
    set_new_password(user, temporary, must_change=True)
    session.add(user)
    _audit(session, admin, "ADMIN_PASSWORD_RESET",
           f"Contraseña temporal para @{user.username}: debe cambiarla al entrar; se cerraron sus sesiones.",
           target_user_id=user.id, severity="WARN")
    session.commit()
    return {
        "status": "password_reset",
        "user_id": user.id,
        "username": user.username,
        "temporary_password": temporary,
        "detail": "Entrégala en privado. Al entrar, la cuenta tendrá que elegir su propia contraseña.",
    }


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
    _guard_target(admin, user, "dar de baja")
    if user.status == "DELETED":
        _bad(f"La cuenta @{user.username} ya estaba dada de baja.", status.HTTP_409_CONFLICT)

    user.status = "DELETED"
    user.deleted_at = datetime.utcnow()
    session.add(user)
    _audit(session, admin, "USER_DELETED", f"Cuenta @{user.username} ({user.role}) dada de baja por SuperAdmin.",
           target_user_id=user.id, severity="CRITICAL")
    session.commit()
    return {"status": "deleted", "user_id": user.id, "username": user.username}


# ==============================================================================
# Tareas automáticas (app/jobs.py) — estado y ejecución manual
# ==============================================================================
@router.get("/jobs")
def list_background_jobs(admin: User = Depends(get_current_superadmin)):
    """Estado de las tareas automáticas: cada cuánto corren, la última ejecución y su resultado."""
    return {"enabled": jobs.enabled(), "jobs": [task.as_dict() for task in jobs.JOBS.values()]}


@router.post("/jobs/{name}/run")
def run_background_job_now(
    name: str,
    admin: User = Depends(get_current_superadmin),
    session: Session = Depends(get_session),
):
    """Corre una tarea automática ahora mismo (queda en la bitácora)."""
    if name not in jobs.JOBS:
        raise HTTPException(status_code=404, detail=f"No existe la tarea '{name}'.")
    task = jobs.run_job(name)
    _audit(session, admin, "JOB_RUN_MANUAL", f"Tarea '{name}' ejecutada a mano: {task.last_summary}")
    session.commit()
    return task.as_dict()
