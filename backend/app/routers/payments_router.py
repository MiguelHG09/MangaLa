"""
Motor financiero para el lector y el autor (HU-05, HU-06, HU-07, HU-08, HU-09, HU-11).
Vistas: M10 Billetera y checkout · M4 desbloqueo, preventa y merch · W6 Centro financiero del Mangala.
Las reglas de dinero (precios, comisiones, repartos, saldos) viven en app/finance.py.
"""
from datetime import datetime, timedelta
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import finance, torneo
from ..auth import get_current_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterUnlock,
    CommerceOrder,
    CommerceOrderItem,
    CreatorEarning,
    CreatorPayoutWithdrawal,
    DigitalVolume,
    MangalaProfile,
    MerchItem,
    PlatformPricingConfig,
    PresaleCampaign,
    SecurityAuditLog,
    SmartSplitContract,
    Subscription,
    TokenLedger,
    TokenPackage,
    TournamentEdition,
    TournamentEnrollment,
    User,
    VolumePurchase,
    Work,
)
from ..visibility import (
    FREE_CHAPTERS,
    is_age_blocked,
    is_author_or_admin,
    is_chapter_free,
    is_chapter_released,
    is_work_visible,
)

router = APIRouter(
    prefix="/api/payments",
    tags=["2. Motor Financiero: Plumas, Suscripciones, Preventa, Merch y Retiros (M10, M4, W6)"],
)

# Configuraciones que el lector puede ver (el resto es interno de SA4).
PUBLIC_CONFIG_KEYS = {
    "CHAPTER_UNLOCK_TOKENS", "DIGITAL_VOLUME_TOKENS", "SUGGESTED_TIP_TOKENS", "MANGALA_PASS_USD",
    "MANGALA_PRO_USD", "PRESALE_UNIT_USD", "EXCHANGE_RATE_HNL", "TOKEN_VALUE_USD", "WEB_TOPUP_BONUS_PCT",
    "FAST_PASS_DAYS", "VOTES_PER_MONTH", "PASS_EXTRA_VOTES",
}
EARNING_LABELS = {
    "CHAPTER_UNLOCK": "Desbloqueo de capítulos",
    "TIP": "Propinas",
    "PRESALE": "Preventa física (Balam Escrow)",
    "DIGITAL_VOLUME": "Tomos digitales",
    "MERCH": "Regalías de merch",
    "SALDO_INICIAL": "Saldo anterior",
}


class CheckoutRequest(BaseModel):
    item_type: Literal["TOKEN_PACK", "SUBSCRIPTION", "PRESALE", "MERCH", "DIGITAL_VOLUME"]
    token_package_id: Optional[int] = None
    plan: Optional[str] = None  # PASE_LECTOR | MANGALA_PRO
    presale_campaign_id: Optional[int] = None
    merch_item_id: Optional[int] = None
    volume_id: Optional[int] = None
    quantity: int = Field(default=1, ge=1, le=5)
    payment_method: str = "CARD_HN"  # CARD_HN | TIGO_KASH_HN
    sales_channel: str = "WEB"  # WEB | APP_STORE | PLAY_STORE
    delivery_city: Optional[str] = Field(default=None, max_length=120)


class WithdrawRequest(BaseModel):
    amount_usd: float = Field(gt=0)
    bank_name: Optional[str] = None  # Se ignora: el retiro va a la cuenta registrada en el perfil (W2)


class FastPassRequest(BaseModel):
    enabled: bool


def _lock(session: Session, model, row_id: int):
    return session.exec(
        select(model).where(model.id == row_id).with_for_update().execution_options(populate_existing=True)
    ).first()


def _local(session: Session, user: User, amount_usd: float) -> float:
    _, rate = finance.local_currency(session, user)
    return finance.usd(amount_usd * rate)


def _order_view(session: Session, order: CommerceOrder) -> dict:
    items = session.exec(select(CommerceOrderItem).where(CommerceOrderItem.order_id == order.id)).all()
    return {"order": order, "items": items}


def _require_delivery(city: Optional[str]) -> str:
    city = (city or "").strip()
    if len(city) < 3:
        raise HTTPException(status_code=400, detail="Escribe la ciudad de entrega para el envío físico.")
    return city


# ==============================================================================
# CATÁLOGO PÚBLICO (M10, M4, W1)
# ==============================================================================
@router.get("/catalog")
def get_payment_and_merch_catalog(session: Session = Depends(get_session)):
    """Paquetes de Plumas activos, planes, preventas abiertas y merch activo. Los precios son los del servidor."""
    now = datetime.utcnow()
    configs = session.exec(select(PlatformPricingConfig).order_by(PlatformPricingConfig.id)).all()
    presales = session.exec(select(PresaleCampaign).where(PresaleCampaign.escrow_status == "COLLECTING_IN_ESCROW")).all()
    return {
        "pricing_configs": [c for c in configs if c.config_key in PUBLIC_CONFIG_KEYS],
        "token_packages": session.exec(
            select(TokenPackage).where(TokenPackage.is_active == True).order_by(TokenPackage.sort_order)  # noqa: E712
        ).all(),
        "subscription_plans": [
            {"plan": plan, "label": meta["label"], "price_usd": finance.config(session, meta["price_key"])}
            for plan, meta in finance.PLANS.items()
        ],
        "presale_campaigns": [p for p in presales if p.closes_at is None or p.closes_at > now],
        "merch_items": session.exec(select(MerchItem).where(MerchItem.is_active == True)).all(),  # noqa: E712
        "simulated_payments": True,
    }


# ==============================================================================
# M10 — BILLETERA DEL LECTOR
# ==============================================================================
@router.get("/wallet")
def get_wallet(current_user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    """M10 (HU-05, HU-11): saldo, paquetes con su bono por canal, planes, preventas abiertas, movimientos y recibos."""
    subs = finance.refresh_subscriptions(session, current_user)
    session.commit()
    session.refresh(current_user)
    currency, rate = finance.local_currency(session, current_user)
    web_bonus_pct = finance.config(session, "WEB_TOPUP_BONUS_PCT")
    discount_pct = finance.config(session, "PASS_PRESALE_DISCOUNT_PCT") if current_user.has_mangala_pass else 0
    now = datetime.utcnow()

    packages = []
    for pkg in session.exec(
        select(TokenPackage).where(TokenPackage.is_active == True).order_by(TokenPackage.sort_order)  # noqa: E712
    ).all():
        web_bonus = round(pkg.base_tokens * web_bonus_pct / 100)
        packages.append(
            {
                "id": pkg.id, "code": pkg.code, "name": pkg.name, "base_tokens": pkg.base_tokens,
                "bonus_tokens": pkg.bonus_tokens, "price_usd": pkg.price_usd,
                "price_local": finance.usd(pkg.price_usd * rate),
                "tokens_in_app": pkg.base_tokens + pkg.bonus_tokens,
                "tokens_on_web": pkg.base_tokens + pkg.bonus_tokens + web_bonus,
                "web_bonus_tokens": web_bonus,
            }
        )

    plans = []
    for plan, meta in finance.PLANS.items():
        price = finance.config(session, meta["price_key"])
        active = finance.active_subscription(session, current_user, plan)
        plans.append(
            {"plan": plan, "label": meta["label"], "price_usd": price, "price_local": finance.usd(price * rate),
             "active_subscription": active}
        )

    presales = []
    for campaign in session.exec(
        select(PresaleCampaign).where(PresaleCampaign.escrow_status == "COLLECTING_IN_ESCROW")
    ).all():
        if campaign.closes_at is not None and campaign.closes_at <= now:
            continue
        work = session.get(Work, campaign.work_id)
        if not work or work.moderation_status != "PUBLISHED" or is_age_blocked(work, current_user):
            continue
        unit = finance.usd(campaign.unit_price_usd * (1 - discount_pct / 100))
        presales.append(
            {"campaign": campaign, "work_title": work.title, "your_unit_price_usd": unit,
             "your_unit_price_local": finance.usd(unit * rate), "pass_discount_pct": discount_pct}
        )

    ledger = session.exec(
        select(TokenLedger).where(TokenLedger.user_id == current_user.id).order_by(TokenLedger.id.desc()).limit(30)
    ).all()
    orders = session.exec(
        select(CommerceOrder).where(CommerceOrder.user_id == current_user.id).order_by(CommerceOrder.id.desc()).limit(10)
    ).all()
    return {
        "token_balance": current_user.token_balance,
        "has_mangala_pass": current_user.has_mangala_pass,
        "currency": {"code": currency, "rate": rate},
        "token_value_usd": finance.config(session, "TOKEN_VALUE_USD"),
        "pricing": {
            "chapter_unlock_tokens": int(finance.config(session, "CHAPTER_UNLOCK_TOKENS")),
            "suggested_tip_tokens": int(finance.config(session, "SUGGESTED_TIP_TOKENS")),
            "web_topup_bonus_pct": web_bonus_pct,
            "pass_presale_discount_pct": finance.config(session, "PASS_PRESALE_DISCOUNT_PCT"),
        },
        "payment_methods": sorted(finance.PAYMENT_METHODS),
        "packages": packages,
        "plans": plans,
        "presales": presales,
        "subscriptions": subs,
        "ledger": ledger,
        "orders": [_order_view(session, o) for o in orders],
        "simulated_payments": True,
    }


@router.get("/orders/{order_id}")
def get_order_receipt(
    order_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    """M10: recibo digital (#ML-XXXXXX). Solo lo ve su dueño o un SuperAdmin."""
    order = session.get(CommerceOrder, order_id)
    if not order or (order.user_id != current_user.id and current_user.role != "SUPERADMIN"):
        raise HTTPException(status_code=404, detail="Recibo no encontrado.")
    return _order_view(session, order)


@router.post("/checkout")
def process_checkout(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    M10 / M4 / W6: compra de paquete de Plumas, suscripción, preventa física, merch o tomo digital.
    El cliente solo indica QUÉ compra; el precio, las Plumas y las comisiones los calcula el servidor.
    Pago simulado: se aprueba al instante (ver app/finance.py).
    """
    user = finance.lock_user(session, current_user.id)
    channel = finance.validate_channel(payload.sales_channel)
    method = finance.validate_payment_method(payload.payment_method)
    fee_pct = finance.channel_fee_pct(session, channel)
    currency, rate = finance.local_currency(session, user)
    now = datetime.utcnow()

    category = ""
    total = 0.0
    tokens_to_add = 0
    escrow_status = "COMPLETED"
    delivery_city = None
    items: List[dict] = []
    earnings: List[dict] = []
    after: dict = {}

    if payload.item_type == "TOKEN_PACK":
        pkg = session.get(TokenPackage, payload.token_package_id or 0)
        if not pkg or not pkg.is_active:
            raise HTTPException(status_code=404, detail="Paquete de Plumas no disponible.")
        web_bonus = round(pkg.base_tokens * finance.config(session, "WEB_TOPUP_BONUS_PCT") / 100) if channel == "WEB" else 0
        tokens_to_add = pkg.base_tokens + pkg.bonus_tokens + web_bonus
        category, total = "TOKENS", pkg.price_usd
        extra = f" + {web_bonus} bono web" if web_bonus else ""
        items.append({"item_type": "TOKEN_PACK", "token_package_id": pkg.id, "quantity": 1, "unit_price_usd": pkg.price_usd,
                      "description": f"{pkg.name} — {pkg.base_tokens} + {pkg.bonus_tokens} bono{extra}"})

    elif payload.item_type == "SUBSCRIPTION":
        plan = (payload.plan or "").upper()
        if plan not in finance.PLANS:
            raise HTTPException(status_code=400, detail="Plan inválido (PASE_LECTOR o MANGALA_PRO).")
        if plan == "MANGALA_PRO" and not session.exec(select(MangalaProfile).where(MangalaProfile.user_id == user.id)).first():
            raise HTTPException(status_code=403, detail="Mangala Pro es para autores: activa tu perfil Mangala en el Web Studio.")
        if finance.active_subscription(session, user, plan):
            raise HTTPException(status_code=409, detail="Ya tienes este plan activo.")
        price = finance.config(session, finance.PLANS[plan]["price_key"])
        category, total = "SUBSCRIPTION", price
        items.append({"item_type": "SUBSCRIPTION", "quantity": 1, "unit_price_usd": price,
                      "description": f"{finance.PLANS[plan]['label']} — 1 mes"})
        after["plan"] = plan

    elif payload.item_type == "PRESALE":
        campaign = _lock(session, PresaleCampaign, payload.presale_campaign_id or 0)
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaña de preventa no encontrada.")
        if campaign.escrow_status != "COLLECTING_IN_ESCROW" or (campaign.closes_at and campaign.closes_at <= now):
            raise HTTPException(status_code=409, detail="Esta preventa ya cerró.")
        work = session.get(Work, campaign.work_id)
        if not work or work.moderation_status != "PUBLISHED":
            raise HTTPException(status_code=404, detail="Campaña de preventa no encontrada.")
        if is_age_blocked(work, user):
            raise HTTPException(status_code=403, detail="Esta obra es para mayores de 16 años.")
        delivery_city = _require_delivery(payload.delivery_city)
        discount = finance.config(session, "PASS_PRESALE_DISCOUNT_PCT") if finance.active_subscription(session, user, "PASE_LECTOR") else 0
        unit = finance.usd(campaign.unit_price_usd * (1 - discount / 100))
        category, total, escrow_status = "WINNER_PRESALE", unit * payload.quantity, "HELD_ESCROW"
        campaign.reserved_copies += payload.quantity
        session.add(campaign)
        label = f" (−{discount:g} % Pase MangaLa)" if discount else ""
        items.append({"item_type": "PRESALE_BOOK", "presale_campaign_id": campaign.id, "quantity": payload.quantity,
                      "unit_price_usd": unit, "description": f"{campaign.edition_title}{label}"})
        earnings.append({"work": work, "source_type": "PRESALE", "gross_usd": total,
                         "platform_pct": finance.config(session, "PLATFORM_PRESALE_FEE_PCT"),
                         "available_at": campaign.closes_at or now + timedelta(days=45)})

    elif payload.item_type == "MERCH":
        item = _lock(session, MerchItem, payload.merch_item_id or 0)
        if not item or not item.is_active:
            raise HTTPException(status_code=404, detail="Artículo no disponible.")
        work = session.get(Work, item.work_id)
        if not work or work.moderation_status != "PUBLISHED":
            raise HTTPException(status_code=404, detail="Artículo no disponible.")
        if is_age_blocked(work, user):
            raise HTTPException(status_code=403, detail="Esta obra es para mayores de 16 años.")
        if item.stock_available < payload.quantity:
            raise HTTPException(status_code=409, detail=f"Solo quedan {item.stock_available} unidades.")
        delivery_city = _require_delivery(payload.delivery_city)
        item.stock_available -= payload.quantity
        session.add(item)
        category, total = "MERCH", item.price_usd * payload.quantity
        items.append({"item_type": "MERCH_ITEM", "merch_item_id": item.id, "quantity": payload.quantity,
                      "unit_price_usd": item.price_usd, "description": item.name})
        earnings.append({"work": work, "source_type": "MERCH", "gross_usd": total,
                         "platform_pct": 100 - item.author_royalty_pct})

    elif payload.item_type == "DIGITAL_VOLUME":
        volume = session.get(DigitalVolume, payload.volume_id or 0)
        work = session.get(Work, volume.work_id) if volume else None
        if not volume or not volume.is_active or not work or not is_work_visible(work, user, session):
            raise HTTPException(status_code=404, detail="Tomo digital no disponible.")
        if is_age_blocked(work, user):
            raise HTTPException(status_code=403, detail="Esta obra es para mayores de 16 años.")
        if session.exec(select(VolumePurchase).where(VolumePurchase.user_id == user.id,
                                                     VolumePurchase.volume_id == volume.id)).first():
            raise HTTPException(status_code=409, detail="Ya compraste este tomo: está en tu Bóveda (M11).")
        category, total = "DIGITAL_VOLUME", volume.price_usd
        items.append({"item_type": "DIGITAL_VOLUME", "quantity": 1, "unit_price_usd": volume.price_usd,
                      "description": volume.title})
        earnings.append({"work": work, "source_type": "DIGITAL_VOLUME", "gross_usd": total,
                         "platform_pct": finance.config(session, "PLATFORM_CHAPTER_FEE_PCT")})
        after["volume"] = volume

    total = finance.usd(total)
    order = CommerceOrder(
        user_id=user.id,
        receipt_folio=finance.new_folio(session, CommerceOrder, "receipt_folio", "#ML-"),
        order_category=category,
        payment_method=method,
        subtotal_usd=total,
        shipping_usd=0.0,
        total_usd=total,
        total_local=finance.usd(total * rate),
        currency_code=currency,
        tokens_added=tokens_to_add,
        delivery_city=delivery_city,
        escrow_status=escrow_status,
        sales_channel=channel,
        store_fee_usd=finance.usd(total * fee_pct / 100),
    )
    session.add(order)
    session.flush()

    for data in items:
        session.add(CommerceOrderItem(order_id=order.id, **data))
    for spec in earnings:
        finance.record_earnings(
            session, work=spec["work"], source_type=spec["source_type"], gross_usd=spec["gross_usd"],
            store_fee_pct=fee_pct, platform_pct=spec["platform_pct"], order_id=order.id,
            available_at=spec.get("available_at"),
        )

    subscription = None
    if tokens_to_add:
        finance.add_tokens(session, user, tokens_to_add, tx_type="TOPUP_PURCHASE",
                           description=f"Recarga {items[0]['description']} ({order.receipt_folio})")
    if "plan" in after:
        subscription = Subscription(
            user_id=user.id, plan=after["plan"], status="ACTIVE", price_usd=total, sales_channel=channel,
            started_at=now, current_period_end=now + timedelta(days=int(finance.config(session, "SUBSCRIPTION_DAYS"))),
        )
        session.add(subscription)
        session.flush()
        finance.refresh_subscriptions(session, user)
    if "volume" in after:
        session.add(VolumePurchase(user_id=user.id, volume_id=after["volume"].id, order_id=order.id, price_usd=total))

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Esta compra ya se registró. Revisa tu historial.")
    session.refresh(order)
    session.refresh(user)
    if subscription is not None:
        session.refresh(subscription)
    view = _order_view(session, order)
    return {
        "status": "approved",
        "simulated_payment": True,
        "receipt_folio": order.receipt_folio,
        "escrow_status": order.escrow_status,
        "tokens_added": tokens_to_add,
        "new_token_balance": user.token_balance,
        "has_mangala_pass": user.has_mangala_pass,
        "subscription": subscription,
        "order": view["order"],
        "items": view["items"],
    }


@router.post("/subscriptions/{subscription_id}/cancel")
def cancel_subscription(
    subscription_id: int, current_user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    """M10 / W6 (HU-11): cancela la renovación. Los beneficios siguen hasta el fin del periodo pagado."""
    sub = session.get(Subscription, subscription_id)
    if not sub or sub.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Suscripción no encontrada.")
    if sub.status != "ACTIVE":
        raise HTTPException(status_code=409, detail="Esta suscripción ya no está activa.")
    sub.status = "CANCELLED"
    sub.cancelled_at = datetime.utcnow()
    session.add(sub)
    session.commit()
    session.refresh(sub)
    return {"status": "cancelled", "subscription": sub, "benefits_until": sub.current_period_end}


# ==============================================================================
# M4 — DESBLOQUEO DE CAPÍTULO CON PLUMAS (70 / 30)
# ==============================================================================
@router.post("/chapters/{chapter_id}/unlock")
def unlock_chapter_with_tokens(
    chapter_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M4 (HU-06): desbloquea un capítulo de estreno. 70 % del neto va al autor (o a la dupla)."""
    chapter = session.get(Chapter, chapter_id)
    work = session.get(Work, chapter.work_id) if chapter else None
    if not chapter or not work or not is_chapter_released(chapter) or not is_work_visible(work, current_user, session):
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")
    if is_age_blocked(work, current_user):
        raise HTTPException(status_code=403, detail="Esta obra es para mayores de 16 años.")

    def result(state: str, paid: int = 0) -> dict:
        return {"status": state, "chapter_id": chapter.id, "tokens_paid": paid,
                "new_token_balance": current_user.token_balance, "token_balance": current_user.token_balance,
                "vote_enabled_after_read": True}

    if is_author_or_admin(work, current_user, session):
        return result("author_access")
    if is_chapter_free(chapter):
        return result("free")

    def already() -> bool:
        return session.exec(select(ChapterUnlock).where(ChapterUnlock.user_id == current_user.id,
                                                        ChapterUnlock.chapter_id == chapter.id)).first() is not None

    if already():
        return result("already_unlocked")
    user = finance.lock_user(session, current_user.id)
    if already():  # otra petición simultánea se adelantó
        return result("already_unlocked")

    cost = chapter.token_cost if chapter.token_cost > 0 else int(finance.config(session, "CHAPTER_UNLOCK_TOKENS"))
    platform_pct = finance.config(session, "PLATFORM_CHAPTER_FEE_PCT")
    finance.spend_tokens(
        session, user, cost, tx_type="CHAPTER_UNLOCK", work=work, chapter_id=chapter.id,
        earning_source="CHAPTER_UNLOCK", platform_pct=platform_pct, creator_share_pct=int(100 - platform_pct),
        description=f"Desbloqueo Cap. {chapter.chapter_number} — {chapter.title}",
    )
    session.add(ChapterUnlock(user_id=user.id, chapter_id=chapter.id, tokens_paid=cost))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        session.refresh(current_user)
        return result("already_unlocked")
    session.refresh(user)
    return result("unlocked", cost)


# ==============================================================================
# W6 — CENTRO FINANCIERO DEL MANGALA (HU-08, HU-09)
# ==============================================================================
def _author_work_ids(session: Session, profile: MangalaProfile) -> List[int]:
    own = session.exec(select(Work.id).where(Work.author_profile_id == profile.id)).all()
    shared = session.exec(
        select(SmartSplitContract.work_id).where(SmartSplitContract.collaborator_author_id == profile.id,
                                                 SmartSplitContract.active == True)  # noqa: E712
    ).all()
    return sorted(set(own) | set(shared))


def _fast_pass_rows(session: Session, profile: MangalaProfile) -> List[dict]:
    now = datetime.utcnow()
    days = int(finance.config(session, "FAST_PASS_DAYS"))
    rows = []
    works = session.exec(select(Work).where(Work.author_profile_id == profile.id).order_by(Work.id)).all()
    for work in works:
        chapters = session.exec(
            select(Chapter).where(Chapter.work_id == work.id, Chapter.moderation_status == "PUBLISHED")
            .order_by(Chapter.chapter_number.desc()).limit(3)
        ).all()
        for ch in reversed(chapters):
            free = is_chapter_free(ch)
            rows.append({
                "work_id": work.id, "work_title": work.title, "publication_status": work.publication_status,
                "chapter_id": ch.id, "chapter_number": ch.chapter_number, "title": ch.title,
                "published_at": ch.published_at, "token_cost": ch.token_cost,
                "fast_pass_until": None if free else ch.fast_pass_until, "is_free": free,
                "can_enable": free and work.publication_status == "ONGOING" and ch.chapter_number > FREE_CHAPTERS
                and ch.published_at + timedelta(days=days) > now,
                "can_release": not free,
            })
    return rows


# Pesos del puntaje oficial del torneo (HU-07.2, DoD-3): 40 % votos + 35 % retención + 15 % rating + 10 % editorial.
SCORE_WEIGHTS = {"votes": 40, "retention": 35, "rating": 15, "editorial": 10}
TOURNAMENT_HISTORY_DAYS = 90


@router.get("/studio/tournament")
def get_creator_tournament_score(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W6 (HU-08): desglose del puntaje del torneo de cada obra del autor (o de su dupla): votos verificados
    frente al líder de su edición, retención, rating y evaluación editorial con su peso, puntaje oficial,
    posición en la liga y si ya llega al mínimo de lectores verificados. Torneos abiertos y los cerrados
    en los últimos 90 días.
    """
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
    if not profile:
        return {"weights": SCORE_WEIGHTS, "entries": []}
    work_ids = _author_work_ids(session, profile)
    if not work_ids:
        return {"weights": SCORE_WEIGHTS, "entries": []}
    since = datetime.utcnow() - timedelta(days=TOURNAMENT_HISTORY_DAYS)
    enrollments = session.exec(
        select(TournamentEnrollment)
        .join(TournamentEdition, TournamentEdition.id == TournamentEnrollment.tournament_id)
        .where(
            TournamentEnrollment.work_id.in_(work_ids),
            (TournamentEdition.status.in_(["ACTIVE", "SCHEDULED"])) | (TournamentEdition.ends_at >= since),
        )
        .order_by(TournamentEdition.ends_at.desc())
    ).all()
    entries = []
    for enrollment in enrollments:
        tournament = session.get(TournamentEdition, enrollment.tournament_id)
        work = session.get(Work, enrollment.work_id)
        rivals = session.exec(
            select(TournamentEnrollment)
            .join(Work, Work.id == TournamentEnrollment.work_id)
            .where(
                TournamentEnrollment.tournament_id == tournament.id,
                TournamentEnrollment.is_disqualified == False,  # noqa: E712
                Work.moderation_status == "PUBLISHED",
            )
        ).all()
        ranking = sorted(rivals, key=lambda e: (-e.final_score, -e.verified_votes, e.id))
        position = next((i for i, e in enumerate(ranking, start=1) if e.id == enrollment.id), None)
        leader_votes, mean_retention = torneo.estadisticas_edicion(rivals)
        entries.append(
            {
                "tournament": {
                    "id": tournament.id, "name": tournament.name, "league": tournament.league,
                    "status": tournament.status, "ends_at": tournament.ends_at,
                    "min_verified_readers": tournament.min_verified_readers,
                },
                "work": {"id": work.id, "title": work.title},
                "components": {
                    "verified_votes": enrollment.verified_votes,
                    "leader_votes": leader_votes,
                    "votes_pct_of_leader": round(100 * enrollment.verified_votes / leader_votes, 1) if leader_votes else 0.0,
                    "retention_rate": round(enrollment.retention_rate, 1),
                    # La que entra al puntaje (HU-21): promedio bayesiano con el mínimo de lectores del torneo.
                    "retention_adjusted": round(
                        torneo.retencion_ajustada(enrollment, mean_retention, tournament.min_verified_readers), 1),
                    "rating_avg": round(enrollment.rating_avg, 2),
                    "editorial_score": round(enrollment.editorial_score, 1),
                },
                "verified_readers": enrollment.verified_readers,
                "meets_min_readers": enrollment.verified_readers >= tournament.min_verified_readers,
                "final_score": round(enrollment.final_score, 1),
                "position": None if enrollment.is_disqualified else position,
                "competitors": len(ranking),
                "is_disqualified": enrollment.is_disqualified,
                "is_winner": enrollment.is_winner,
                "final_rank": enrollment.final_rank,
            }
        )
    return {"weights": SCORE_WEIGHTS, "entries": entries}


@router.get("/studio/finance")
def get_creator_finance(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W6: saldo real calculado desde los libros, desglose por fuente, preventas, retiros y Fast-Pass."""
    currency, rate = finance.local_currency(session, current_user)
    min_payout = finance.config(session, "MIN_PAYOUT_USD")
    profile = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
    if not profile:
        return {
            "profile": None, "available_usd": 0.0, "available_hnl": 0.0, "pending_usd": 0.0,
            "revenue_split": {"chapter_tokens_70pct_usd": 0.0, "reader_tips_90pct_usd": 0.0, "official_merch_royalties_usd": 0.0},
            "breakdown": [], "recent_earnings": [], "presale_campaigns_escrow": [], "withdrawal_history": [],
            "fast_pass_chapters": [], "min_payout_usd": min_payout, "can_withdraw": False,
            "withdraw_blocked_reason": "Activa tu perfil Mangala en el Web Studio para cobrar.",
            "currency": {"code": currency, "rate": rate},
            "hnl_rate": finance.hnl_rate(session),
        }

    balance = finance.sync_profile_cache(session, profile)
    session.commit()

    sums = session.exec(
        select(CreatorEarning.source_type, func.sum(CreatorEarning.gross_usd), func.sum(CreatorEarning.store_fee_usd),
               func.sum(CreatorEarning.platform_fee_usd), func.sum(CreatorEarning.net_usd))
        .where(CreatorEarning.mangala_profile_id == profile.id)
        .group_by(CreatorEarning.source_type)
    ).all()
    breakdown = [
        {"source_type": src, "label": EARNING_LABELS.get(src, src), "gross_usd": finance.usd(g or 0),
         "store_fee_usd": finance.usd(s or 0), "platform_fee_usd": finance.usd(p or 0), "net_usd": finance.usd(n or 0)}
        for src, g, s, p, n in sums
    ]
    net_by = {row["source_type"]: row["net_usd"] for row in breakdown}

    titles = {w.id: w.title for w in session.exec(select(Work)).all()}
    recent = session.exec(
        select(CreatorEarning).where(CreatorEarning.mangala_profile_id == profile.id)
        .order_by(CreatorEarning.id.desc()).limit(20)
    ).all()

    work_ids = _author_work_ids(session, profile)
    campaigns = session.exec(select(PresaleCampaign).where(PresaleCampaign.work_id.in_(work_ids))).all() if work_ids else []
    escrow_rows = []
    for c in campaigns:
        expected = session.exec(
            select(func.coalesce(func.sum(CreatorEarning.net_usd), 0.0)).where(
                CreatorEarning.mangala_profile_id == profile.id, CreatorEarning.work_id == c.work_id,
                CreatorEarning.source_type == "PRESALE")
        ).one()
        escrow_rows.append({
            "id": c.id, "work_id": c.work_id, "work_title": titles.get(c.work_id, ""), "edition_title": c.edition_title,
            "reserved_copies": c.reserved_copies, "goal_copies": c.goal_copies, "unit_price_usd": c.unit_price_usd,
            "escrow_status": c.escrow_status, "closes_at": c.closes_at, "your_expected_net_usd": finance.usd(float(expected or 0)),
        })

    withdrawals = session.exec(
        select(CreatorPayoutWithdrawal).where(CreatorPayoutWithdrawal.mangala_profile_id == profile.id)
        .order_by(CreatorPayoutWithdrawal.id.desc())
    ).all()

    blocked = ""
    if profile.verification_status == "REJECTED":
        blocked = ("Tu verificación KYC fue rechazada"
                   + (f": {profile.kyc_review_note.rstrip('.')}" if profile.kyc_review_note else "")
                   + ". Corrige tu cuenta bancaria o tu teléfono en 'Mi perfil Mangala' y volverá a revisión.")
    elif profile.verification_status != "VERIFIED":
        blocked = "Tu verificación KYC está pendiente: el SuperAdmin debe aprobarla antes de tu primer retiro."
    elif balance["available_usd"] < min_payout:
        blocked = f"El retiro mínimo es {finance.lempiras(session, min_payout)}."

    return {
        "profile": profile,
        "available_usd": balance["available_usd"],
        "available_hnl": finance.usd(balance["available_usd"] * rate),
        "pending_usd": balance["pending_usd"],
        "paid_out_usd": balance["paid_out_usd"],
        "in_review_usd": balance["in_review_usd"],
        "earned_total_usd": balance["earned_total_usd"],
        "revenue_split": {
            "chapter_tokens_70pct_usd": net_by.get("CHAPTER_UNLOCK", 0.0),
            "reader_tips_90pct_usd": net_by.get("TIP", 0.0),
            "official_merch_royalties_usd": net_by.get("MERCH", 0.0),
        },
        "breakdown": breakdown,
        "recent_earnings": [
            {"earning": e, "work_title": titles.get(e.work_id, ""), "label": EARNING_LABELS.get(e.source_type, e.source_type)}
            for e in recent
        ],
        "presale_campaigns_escrow": escrow_rows,
        "withdrawal_history": withdrawals,
        "fast_pass_chapters": _fast_pass_rows(session, profile),
        "min_payout_usd": min_payout,
        "can_withdraw": not blocked,
        "withdraw_blocked_reason": blocked,
        "currency": {"code": currency, "rate": rate},
        "hnl_rate": finance.hnl_rate(session),
    }


@router.post("/studio/withdraw")
def request_local_bank_withdrawal(
    payload: WithdrawRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W6 (HU-09): solicita un retiro a la cuenta del perfil. Queda PENDING_REVIEW hasta que el SuperAdmin decida (SA1)."""
    found = session.exec(select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)).first()
    if not found:
        raise HTTPException(status_code=403, detail="Activa tu perfil Mangala en el Web Studio para solicitar retiros.")
    if found.verification_status == "REJECTED":
        raise HTTPException(status_code=403, detail="Tu verificación KYC fue rechazada: corrige tus datos en 'Mi perfil Mangala'.")
    if found.verification_status != "VERIFIED":
        raise HTTPException(status_code=403, detail="Tu verificación KYC está pendiente: no puedes retirar todavía.")
    profile = finance.lock_profile(session, found.id)
    amount = finance.usd(payload.amount_usd)
    min_payout = finance.config(session, "MIN_PAYOUT_USD")
    if amount < min_payout:
        raise HTTPException(status_code=400, detail=f"El retiro mínimo es {finance.lempiras(session, min_payout)}.")
    available = finance.author_balance(session, profile.id)["available_usd"]
    if amount > available:
        raise HTTPException(status_code=400, detail=f"No puedes retirar más de tu saldo disponible ({finance.lempiras(session, available)}).")

    withdrawal = CreatorPayoutWithdrawal(
        mangala_profile_id=profile.id,
        withdrawal_folio=finance.new_folio(session, CreatorPayoutWithdrawal, "withdrawal_folio",
                                           f"#ML-{current_user.country_code}-"),
        amount_usd=amount,
        amount_local=_local(session, current_user, amount),
        bank_name=profile.bank_name,
        bank_account_masked=profile.bank_account_masked,
        status="PENDING_REVIEW",
    )
    session.add(withdrawal)
    session.flush()
    session.add(SecurityAuditLog(
        actor_user_id=current_user.id, action="PAYOUT_REQUESTED", target_user_id=current_user.id, severity="INFO",
        details=f"{profile.pen_name} solicitó el retiro {withdrawal.withdrawal_folio} por {finance.lempiras(session, amount)}.",
    ))
    balance = finance.sync_profile_cache(session, profile)
    session.commit()
    session.refresh(withdrawal)
    return {
        "status": "pending_review",
        "withdrawal_folio": withdrawal.withdrawal_folio,
        "amount_usd": withdrawal.amount_usd,
        "amount_local": withdrawal.amount_local,
        "bank_name": withdrawal.bank_name,
        "available_usd": balance["available_usd"],
        "record": withdrawal,
    }


@router.put("/studio/chapters/{chapter_id}/fast-pass")
def set_chapter_fast_pass(
    chapter_id: int,
    payload: FastPassRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """
    W6 (HU-08): activa el Fast-Pass en uno de los últimos 3 capítulos de una obra en curso
    (de pago durante FAST_PASS_DAYS desde su publicación; luego se libera solo) o lo libera antes de tiempo.
    """
    chapter = session.get(Chapter, chapter_id)
    work = session.get(Work, chapter.work_id) if chapter else None
    if not chapter or not work:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")
    if not is_author_or_admin(work, current_user, session):
        raise HTTPException(status_code=403, detail="Solo el autor de la obra puede configurar el Fast-Pass.")
    now = datetime.utcnow()
    days = int(finance.config(session, "FAST_PASS_DAYS"))

    if payload.enabled:
        if work.publication_status != "ONGOING":
            raise HTTPException(status_code=409, detail="El Fast-Pass solo aplica a obras en curso.")
        if chapter.chapter_number <= FREE_CHAPTERS:
            raise HTTPException(status_code=409, detail=f"Los capítulos 1 a {FREE_CHAPTERS} siempre son gratis.")
        last_three = session.exec(
            select(Chapter.id).where(Chapter.work_id == work.id, Chapter.moderation_status == "PUBLISHED")
            .order_by(Chapter.chapter_number.desc()).limit(3)
        ).all()
        if chapter.id not in last_three:
            raise HTTPException(status_code=409, detail="Solo puedes usar Fast-Pass en los últimos 3 capítulos.")
        until = chapter.published_at + timedelta(days=days)
        if until <= now:
            raise HTTPException(status_code=409, detail=f"Este capítulo se publicó hace más de {days} días: ya es gratis para todos.")
        chapter.requires_tokens = True
        chapter.token_cost = int(finance.config(session, "CHAPTER_UNLOCK_TOKENS"))
        chapter.fast_pass_until = until
    else:
        if is_chapter_free(chapter):
            raise HTTPException(status_code=409, detail="Este capítulo ya es gratis para todos.")
        chapter.fast_pass_until = now  # Se libera ya; quien pagó conserva su acceso.

    session.add(chapter)
    session.commit()
    session.refresh(chapter)
    free = is_chapter_free(chapter)
    return {"status": "updated", "chapter_id": chapter.id, "is_free": free,
            "fast_pass_until": None if free else chapter.fast_pass_until, "token_cost": chapter.token_cost}
