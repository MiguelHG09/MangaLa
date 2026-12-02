"""
Motor financiero de MangaLa (HU-05 a HU-09, HU-11 y HU-34).

Reglas que se cumplen aquí y en ningún otro lado:
- Los precios SIEMPRE salen del servidor (platform_pricing_configs, token_packages, merch_items,
  presale_campaigns, digital_volumes). El cliente solo dice QUÉ compra, nunca cuánto cuesta.
- Orden de las comisiones: primero la tienda o pasarela (15 % App Store / Google Play, ~3.5 % web) y
  después el reparto entre plataforma y autor sobre ese neto:
    capítulos y tomos 70 / 30 · propinas y preventa 90 / 10 · merch: regalía del autor (30 %).
- Smart Split: lo que le toca al autor se divide entre la dupla según su contrato.
- creator_earnings y token_ledger son de SOLO INSERCIÓN (trigger en PostgreSQL): para corregir algo
  se inserta otra fila que lo compense.
- El saldo del autor se calcula desde los libros (ganancias - retiros). La columna
  mangala_profiles.available_earnings_usd es solo una copia para pantallas viejas.
- Los pagos con tarjeta o billetera están SIMULADOS (no hay pasarela real todavía): el pedido se
  aprueba al instante. Al conectar la pasarela, este módulo es el único que hay que tocar.
"""
import secrets
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlmodel import Session, select

from .models import (
    CommerceOrder,
    CommerceOrderItem,
    Country,
    CreatorEarning,
    CreatorPayoutWithdrawal,
    MangalaProfile,
    PlatformPricingConfig,
    PresaleCampaign,
    SecurityAuditLog,
    SmartSplitContract,
    Subscription,
    TokenLedger,
    User,
    Work,
)

APP_CHANNELS = {"APP_STORE", "PLAY_STORE"}
SALES_CHANNELS = APP_CHANNELS | {"WEB"}
PAYMENT_METHODS = {"CARD_HN", "TIGO_KASH_HN"}

# Estados de un retiro que "apartan" saldo del autor (el rechazado lo devuelve).
WITHDRAWAL_HOLDING = ("PENDING_REVIEW", "APPROVED", "PAID")

# Valores por defecto si el SuperAdmin aún no los configuró en SA4.
DEFAULTS: Dict[str, float] = {
    "TOKEN_VALUE_USD": 0.025,
    "APP_STORE_FEE_PCT": 15,
    "WEB_GATEWAY_FEE_PCT": 3.5,
    "WEB_TOPUP_BONUS_PCT": 10,
    "MIN_PAYOUT_USD": 25,
    "PLATFORM_CHAPTER_FEE_PCT": 30,
    "PLATFORM_TIP_FEE_PCT": 10,
    "PLATFORM_PRESALE_FEE_PCT": 10,
    "MANGALA_PASS_USD": 2.99,
    "MANGALA_PRO_USD": 4.99,
    "CHAPTER_UNLOCK_TOKENS": 15,
    "SUGGESTED_TIP_TOKENS": 20,
    "FAST_PASS_DAYS": 7,
    "PASS_PRESALE_DISCOUNT_PCT": 10,
    "SUBSCRIPTION_DAYS": 30,
    "EXCHANGE_RATE_HNL": 24.75,
    "WELCOME_BONUS_TOKENS": 120,
    "PRESALE_UNIT_USD": 12.00,
    "VOTES_PER_MONTH": 10,
    "PASS_EXTRA_VOTES": 3,
}

PLANS = {
    "PASE_LECTOR": {"price_key": "MANGALA_PASS_USD", "label": "Pase MangaLa (lector)"},
    "MANGALA_PRO": {"price_key": "MANGALA_PRO_USD", "label": "Mangala Pro (autor)"},
}


# ------------------------------------------------------------------------------
# Configuración (SA4)
# ------------------------------------------------------------------------------
def config(session: Session, key: str) -> float:
    row = session.exec(select(PlatformPricingConfig).where(PlatformPricingConfig.config_key == key)).first()
    if row is not None:
        return float(row.numeric_value)
    return float(DEFAULTS[key])


def channel_fee_pct(session: Session, channel: str) -> float:
    """Comisión de la tienda (app) o de la pasarela (web) para un canal de venta."""
    return config(session, "APP_STORE_FEE_PCT" if channel in APP_CHANNELS else "WEB_GATEWAY_FEE_PCT")


def validate_channel(channel: str) -> str:
    channel = (channel or "").upper()
    if channel not in SALES_CHANNELS:
        raise HTTPException(status_code=400, detail="Canal de venta inválido (usa WEB, APP_STORE o PLAY_STORE).")
    return channel


def validate_payment_method(method: str) -> str:
    if method not in PAYMENT_METHODS:
        raise HTTPException(status_code=400, detail="Método de pago inválido (usa CARD_HN o TIGO_KASH_HN).")
    return method


def usd(value: float) -> float:
    return round(value + 1e-9, 2)


def hnl_rate(session: Session) -> float:
    """Tasa oficial de SA4: Lempiras por 1 dólar. La web muestra todo en Lempiras con ella."""
    return config(session, "EXCHANGE_RATE_HNL")


def lempiras(session: Session, amount_usd: float) -> str:
    """Monto en dólares → texto en Lempiras para mensajes y bitácoras ("L 1,234.50")."""
    return f"L {amount_usd * hnl_rate(session):,.2f}"


# ------------------------------------------------------------------------------
# Moneda local y folios
# ------------------------------------------------------------------------------
def local_currency(session: Session, user: User) -> Tuple[str, float]:
    """(código de moneda, tipo de cambio) del país del usuario. 1 USD = rate moneda local."""
    country = session.get(Country, user.country_code)
    if country:
        return country.currency_code, float(country.exchange_rate_usd)
    return "HNL", config(session, "EXCHANGE_RATE_HNL")


def new_folio(session: Session, model, field: str, prefix: str) -> str:
    """Folio único y no adivinable (#ML-123456)."""
    column = getattr(model, field)
    for _ in range(20):
        folio = f"{prefix}{secrets.randbelow(900000) + 100000}"
        if not session.exec(select(model).where(column == folio)).first():
            return folio
    raise HTTPException(status_code=503, detail="No se pudo generar un folio. Intenta de nuevo.")


# ------------------------------------------------------------------------------
# Bloqueo de filas (evita gastar dos veces el mismo saldo con peticiones simultáneas)
# ------------------------------------------------------------------------------
def lock_user(session: Session, user_id: int) -> User:
    user = session.exec(
        select(User).where(User.id == user_id).with_for_update().execution_options(populate_existing=True)
    ).one()
    return user


def lock_profile(session: Session, profile_id: int) -> MangalaProfile:
    return session.exec(
        select(MangalaProfile)
        .where(MangalaProfile.id == profile_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).one()


# ------------------------------------------------------------------------------
# Ganancias del autor (creator_earnings)
# ------------------------------------------------------------------------------
def work_beneficiaries(session: Session, work: Work) -> List[Tuple[int, int]]:
    """[(mangala_profile_id, porcentaje)] de quienes cobran por la obra (Smart Split o autor único)."""
    split = session.exec(
        select(SmartSplitContract).where(SmartSplitContract.work_id == work.id, SmartSplitContract.active == True)  # noqa: E712
    ).first()
    if split:
        return [
            (split.primary_author_id, split.primary_share_pct),
            (split.collaborator_author_id, split.collaborator_share_pct),
        ]
    return [(work.author_profile_id, 100)]


def record_earnings(
    session: Session,
    *,
    work: Work,
    source_type: str,
    gross_usd: float,
    store_fee_pct: float,
    platform_pct: float,
    chapter_id: Optional[int] = None,
    order_id: Optional[int] = None,
    token_ledger_id: Optional[int] = None,
    available_at: Optional[datetime] = None,
    sign: int = 1,
) -> List[CreatorEarning]:
    """
    Inserta una fila de ganancias por cada autor beneficiario.
    sign=-1 inserta la fila que compensa (reembolso de una preventa fallida).
    """
    store_fee = gross_usd * store_fee_pct / 100
    after_store = gross_usd - store_fee
    platform_fee = after_store * platform_pct / 100
    author_pool = after_store - platform_fee
    rows = []
    for profile_id, pct in work_beneficiaries(session, work):
        row = CreatorEarning(
            mangala_profile_id=profile_id,
            source_type=source_type,
            work_id=work.id,
            chapter_id=chapter_id,
            order_id=order_id,
            token_ledger_id=token_ledger_id,
            gross_usd=round(sign * gross_usd * pct / 100, 4),
            store_fee_usd=round(sign * store_fee * pct / 100, 4),
            platform_fee_usd=round(sign * platform_fee * pct / 100, 4),
            split_pct=pct,
            net_usd=round(sign * author_pool * pct / 100, 4),
            available_at=available_at or datetime.utcnow(),
        )
        session.add(row)
        rows.append(row)
    return rows


def token_spend_fee_pct(session: Session, user: User) -> float:
    """
    Comisión que se descuenta cuando el lector GASTA Tokens: la del canal donde compró su última recarga
    (los Tokens comprados en la app ya pagaron el 15 % a la tienda). Sin recargas previas se usa la de app.
    """
    last_topup = session.exec(
        select(CommerceOrder)
        .where(CommerceOrder.user_id == user.id, CommerceOrder.order_category == "TOKENS",
               CommerceOrder.refunded_at == None)  # noqa: E711
        .order_by(CommerceOrder.id.desc())
    ).first()
    return channel_fee_pct(session, last_topup.sales_channel if last_topup else "APP_STORE")


def spend_tokens(
    session: Session,
    user: User,
    tokens: int,
    *,
    tx_type: str,
    description: str,
    work: Optional[Work] = None,
    chapter_id: Optional[int] = None,
    earning_source: Optional[str] = None,
    platform_pct: Optional[float] = None,
    creator_share_pct: int = 0,
) -> TokenLedger:
    """
    Descuenta Tokens a un lector YA BLOQUEADO con lock_user(), deja el asiento en token_ledger y,
    si hay obra, acredita al autor (o a la dupla) su parte en creator_earnings. No hace commit.
    """
    if tokens <= 0:
        raise HTTPException(status_code=400, detail="La cantidad de Tokens debe ser mayor que cero.")
    if user.token_balance < tokens:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Saldo insuficiente: necesitas {tokens} Tokens y tienes {user.token_balance}. Recarga en la Billetera (M10).",
        )
    user.token_balance -= tokens
    session.add(user)
    ledger = TokenLedger(
        user_id=user.id,
        tx_type=tx_type,
        tokens_delta=-tokens,
        balance_after=user.token_balance,
        related_work_id=work.id if work else None,
        related_chapter_id=chapter_id,
        creator_net_share_pct=creator_share_pct,
        description=description,
    )
    session.add(ledger)
    session.flush()
    if work is not None and earning_source:
        record_earnings(
            session,
            work=work,
            source_type=earning_source,
            gross_usd=tokens * config(session, "TOKEN_VALUE_USD"),
            store_fee_pct=token_spend_fee_pct(session, user),
            platform_pct=platform_pct if platform_pct is not None else 30,
            chapter_id=chapter_id,
            token_ledger_id=ledger.id,
        )
    return ledger


def add_tokens(session: Session, user: User, tokens: int, *, tx_type: str, description: str) -> TokenLedger:
    """Suma Tokens a un lector YA BLOQUEADO y deja el asiento en token_ledger. No hace commit."""
    user.token_balance += tokens
    session.add(user)
    ledger = TokenLedger(
        user_id=user.id, tx_type=tx_type, tokens_delta=tokens, balance_after=user.token_balance, description=description
    )
    session.add(ledger)
    return ledger


# ------------------------------------------------------------------------------
# Saldo del autor (W6, SA1)
# ------------------------------------------------------------------------------
def author_balance(session: Session, profile_id: int) -> Dict[str, float]:
    now = datetime.utcnow()

    def total(*conditions) -> float:
        value = session.exec(
            select(func.coalesce(func.sum(CreatorEarning.net_usd), 0.0)).where(
                CreatorEarning.mangala_profile_id == profile_id, *conditions
            )
        ).one()
        return float(value or 0.0)

    def withdrawn(statuses: Iterable[str]) -> float:
        value = session.exec(
            select(func.coalesce(func.sum(CreatorPayoutWithdrawal.amount_usd), 0.0)).where(
                CreatorPayoutWithdrawal.mangala_profile_id == profile_id,
                CreatorPayoutWithdrawal.status.in_(list(statuses)),
            )
        ).one()
        return float(value or 0.0)

    released = total(CreatorEarning.available_at <= now)
    pending = total(CreatorEarning.available_at > now)
    held = withdrawn(WITHDRAWAL_HOLDING)
    return {
        "available_usd": usd(released - held),
        "pending_usd": usd(pending),
        "earned_total_usd": usd(released + pending),
        "paid_out_usd": usd(withdrawn(["PAID"])),
        "in_review_usd": usd(withdrawn(["PENDING_REVIEW", "APPROVED"])),
    }


def sync_profile_cache(session: Session, profile: MangalaProfile) -> Dict[str, float]:
    """Actualiza la copia del saldo en mangala_profiles (solo para pantallas viejas)."""
    balance = author_balance(session, profile.id)
    profile.available_earnings_usd = balance["available_usd"]
    profile.pending_escrow_usd = balance["pending_usd"]
    session.add(profile)
    return balance


def reconcile_opening_balances(session: Session) -> int:
    """
    Semilla: los saldos de ejemplo de mangala_profiles se crearon antes que el libro de ganancias.
    Inserta una ganancia 'SALDO_INICIAL' para que el libro dé exactamente el saldo que ya se mostraba.
    (La migración 0002 hace lo mismo para las bases que ya existían.)
    """
    now = datetime.utcnow()
    created = 0
    for profile in session.exec(select(MangalaProfile)).all():
        balance = author_balance(session, profile.id)
        diff = round(profile.available_earnings_usd - balance["available_usd"], 4)
        if diff > 0.004:
            session.add(
                CreatorEarning(
                    mangala_profile_id=profile.id, source_type="SALDO_INICIAL", gross_usd=diff,
                    store_fee_usd=0.0, platform_fee_usd=0.0, split_pct=100, net_usd=diff,
                    available_at=now - timedelta(days=60),
                )
            )
            created += 1
    session.flush()
    for profile in session.exec(select(MangalaProfile)).all():
        sync_profile_cache(session, profile)
    return created


# ------------------------------------------------------------------------------
# Suscripciones (HU-11)
# ------------------------------------------------------------------------------
def refresh_subscriptions(session: Session, user: User) -> List[Subscription]:
    """Vence las suscripciones cuyo periodo terminó y ajusta has_mangala_pass. No hace commit."""
    now = datetime.utcnow()
    subs = session.exec(
        select(Subscription).where(Subscription.user_id == user.id).order_by(Subscription.id.desc())
    ).all()
    for sub in subs:
        if sub.status in ("ACTIVE", "CANCELLED") and sub.current_period_end <= now:
            sub.status = "EXPIRED"
            session.add(sub)
    has_pass = any(
        s.plan == "PASE_LECTOR" and s.status in ("ACTIVE", "CANCELLED") and s.current_period_end > now for s in subs
    )
    if user.has_mangala_pass != has_pass:
        user.has_mangala_pass = has_pass
        session.add(user)
    return subs


def active_subscription(session: Session, user: User, plan: str) -> Optional[Subscription]:
    now = datetime.utcnow()
    return session.exec(
        select(Subscription).where(
            Subscription.user_id == user.id,
            Subscription.plan == plan,
            Subscription.status.in_(["ACTIVE", "CANCELLED"]),
            Subscription.current_period_end > now,
        )
    ).first()


# ------------------------------------------------------------------------------
# Cierre de preventas de Balam Escrow (HU-07) — lo usan SA1 y la tarea automática
# ------------------------------------------------------------------------------
def settle_presale(session: Session, campaign: PresaleCampaign, actor_user_id: Optional[int]) -> Dict[str, object]:
    """
    Cierra una preventa YA BLOQUEADA (with_for_update). No hace commit.
    - Meta alcanzada → IN_PRINTING: los pedidos pasan a COMPLETED (orden a la imprenta).
    - Meta no alcanzada → REFUNDED: reembolso del 100 % y se insertan ganancias negativas que
      compensan las de cada pedido (creator_earnings es de solo inserción).
    actor_user_id=None significa que lo cerró la tarea automática al vencer el plazo.
    """
    now = datetime.utcnow()
    goal_reached = campaign.reserved_copies >= campaign.goal_copies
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
    who = "SuperAdmin" if actor_user_id else "Cierre automático al vencer el plazo"
    session.add(SecurityAuditLog(
        actor_user_id=actor_user_id,
        action="PRESALE_SETTLED",
        severity="INFO" if goal_reached else "WARN",
        details=f"{who}: preventa '{campaign.edition_title}' {campaign.reserved_copies}/{campaign.goal_copies} copias -> "
                f"{campaign.escrow_status}. Pedidos: {len(orders)}. Reembolsado: ${refunded_usd:.2f} USD.",
    ))
    return {"status": campaign.escrow_status, "orders_affected": len(orders), "refunded_usd": usd(refunded_usd)}
