import random
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import (
    Chapter,
    ChapterUnlock,
    CommerceOrder,
    CommerceOrderItem,
    CreatorPayoutWithdrawal,
    MangalaProfile,
    MerchItem,
    PlatformPricingConfig,
    PresaleCampaign,
    TokenLedger,
    TokenPackage,
    User,
)

router = APIRouter(
    prefix="/api/payments",
    tags=["2. Motor Financiero Priorizado: Tokens, Pre-orden y Merch (M10, M4, W6)"],
)


class CheckoutRequest(BaseModel):
    order_category: str = "TOKENS"  # TOKENS | WINNER_PRESALE | MERCH | PASS
    item_description: str = "Paquete Popular — 200 Tokens (+20 Bono)"
    payment_method: str = "CARD_HN"  # CARD_HN | TIGO_KASH_HN
    total_usd: float = 4.99
    tokens_to_add: int = 220
    work_id: int = 1
    delivery_city: str = "Tegucigalpa, F.M., Honduras"


class WithdrawRequest(BaseModel):
    amount_usd: float = 150.00
    bank_name: str = "Banco Atlántida (HN)"


@router.get("/catalog")
def get_payment_and_merch_catalog(session: Session = Depends(get_session)):
    """M10 / M4 / SA4: Devuelve los paquetes de Tokens, configuración de precios, campañas de Pre-orden (Escrow) y Merch Oficial en 3FN."""
    return {
        "pricing_configs": session.exec(select(PlatformPricingConfig)).all(),
        "token_packages": session.exec(select(TokenPackage).order_by(TokenPackage.sort_order)).all(),
        "presale_campaigns": session.exec(select(PresaleCampaign)).all(),
        "merch_items": session.exec(select(MerchItem)).all(),
    }


@router.post("/checkout")
def process_checkout(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M10: Procesa compra en 3FN (commerce_orders + commerce_order_items + token_ledger + presale_campaigns)."""
    folio = f"#ML-{random.randint(10000, 99999)}"
    total_local = round(payload.total_usd * 24.75, 2)
    escrow_status = "HELD_ESCROW" if payload.order_category == "WINNER_PRESALE" else "COMPLETED"

    if payload.order_category == "TOKENS":
        current_user.token_balance += payload.tokens_to_add
        session.add(
            TokenLedger(
                user_id=current_user.id,
                tx_type="TOPUP_PURCHASE",
                tokens_delta=payload.tokens_to_add,
                balance_after=current_user.token_balance,
                description=payload.item_description,
            )
        )
    elif payload.order_category == "PASS":
        current_user.has_mangala_pass = True
        current_user.token_balance += 80
        session.add(
            TokenLedger(
                user_id=current_user.id,
                tx_type="PASS_BONUS",
                tokens_delta=80,
                balance_after=current_user.token_balance,
                description="Bono Mensual MangaLa Pass (+80 Tokens)",
            )
        )
    elif payload.order_category == "WINNER_PRESALE":
        presale = session.exec(
            select(PresaleCampaign).where(PresaleCampaign.work_id == payload.work_id)
        ).first()
        if presale:
            presale.reserved_copies = min(presale.goal_copies, presale.reserved_copies + 1)
            if presale.reserved_copies >= presale.goal_copies:
                presale.escrow_status = "GOAL_REACHED"
            session.add(presale)

    order = CommerceOrder(
        user_id=current_user.id,
        receipt_folio=folio,
        order_category=payload.order_category,
        payment_method=payload.payment_method,
        subtotal_usd=payload.total_usd,
        shipping_usd=0.0,
        total_usd=payload.total_usd,
        total_local=total_local,
        currency_code="HNL",
        tokens_added=payload.tokens_to_add if payload.order_category == "TOKENS" else 0,
        delivery_city=payload.delivery_city,
        escrow_status=escrow_status,
    )
    session.add(current_user)
    session.add(order)
    session.commit()
    session.refresh(order)

    order_item = CommerceOrderItem(
        order_id=order.id,
        item_type=payload.order_category,
        description=payload.item_description,
        quantity=1,
        unit_price_usd=payload.total_usd,
    )
    session.add(order_item)
    session.commit()

    return {
        "status": "approved",
        "receipt_folio": order.receipt_folio,
        "escrow_status": order.escrow_status,
        "new_token_balance": current_user.token_balance,
        "order": order,
        "items": [order_item],
    }


@router.post("/chapters/{chapter_id}/unlock")
def unlock_chapter_with_tokens(
    chapter_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M4 / M11: Desbloquea el próximo capítulo con Tokens y registra asiento en token_ledger."""
    chapter = session.get(Chapter, chapter_id)
    if not chapter:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado.")

    existing = session.exec(
        select(ChapterUnlock).where(
            ChapterUnlock.user_id == current_user.id,
            ChapterUnlock.chapter_id == chapter_id,
        )
    ).first()
    if existing:
        return {
            "status": "already_unlocked",
            "token_balance": current_user.token_balance,
        }

    cost = chapter.token_cost if chapter.requires_tokens else 0
    if current_user.token_balance < cost:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Saldo insuficiente de Tokens. Recarga en la Billetera (M10).",
        )

    current_user.token_balance -= cost
    unlock = ChapterUnlock(
        user_id=current_user.id,
        chapter_id=chapter_id,
        tokens_paid=cost,
    )
    ledger_entry = TokenLedger(
        user_id=current_user.id,
        tx_type="CHAPTER_UNLOCK",
        tokens_delta=-cost,
        balance_after=current_user.token_balance,
        related_work_id=chapter.work_id,
        related_chapter_id=chapter.id,
        creator_net_share_pct=70,
        description=f"Desbloqueo Cap. {chapter.chapter_number} — {chapter.title}",
    )
    session.add(current_user)
    session.add(unlock)
    session.add(ledger_entry)
    session.commit()

    return {
        "status": "unlocked",
        "chapter_id": chapter_id,
        "tokens_paid": cost,
        "new_token_balance": current_user.token_balance,
        "vote_enabled_after_read": True,
    }


@router.get("/studio/finance")
def get_creator_finance(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W6: Resumen financiero 3FN del Mangala (Tokens 70%, Propinas 90%, Merch, Pre-orden Escrow y Retiros)."""
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    presales = session.exec(select(PresaleCampaign)).all()
    withdrawals = (
        session.exec(
            select(CreatorPayoutWithdrawal).where(
                CreatorPayoutWithdrawal.mangala_profile_id == profile.id
            )
        ).all()
        if profile
        else []
    )
    return {
        "profile": profile,
        "available_usd": profile.available_earnings_usd if profile else 642.50,
        "available_hnl": round((profile.available_earnings_usd if profile else 642.50) * 24.75, 2),
        "revenue_split": {
            "chapter_tokens_70pct_usd": 385.00,
            "reader_tips_90pct_usd": 92.50,
            "official_merch_royalties_usd": 165.00,
        },
        "presale_campaigns_escrow": presales,
        "withdrawal_history": withdrawals,
    }


@router.post("/studio/withdraw")
def request_local_bank_withdrawal(
    payload: WithdrawRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W6: Registra en PostgreSQL una solicitud de retiro a banco local centroamericano (queda en PENDING_REVIEW para SA1)."""
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    folio = f"#ML-HN-{random.randint(10000, 99999)}"
    amount_local = round(payload.amount_usd * 24.75, 2)

    withdrawal = None
    if profile:
        withdrawal = CreatorPayoutWithdrawal(
            mangala_profile_id=profile.id,
            withdrawal_folio=folio,
            amount_usd=payload.amount_usd,
            amount_local=amount_local,
            bank_name=payload.bank_name,
            bank_account_masked=profile.bank_account_masked,
            status="PENDING_REVIEW",
        )
        session.add(withdrawal)
        session.commit()
        session.refresh(withdrawal)

    return {
        "status": "pending_review",
        "withdrawal_folio": folio,
        "amount_usd": payload.amount_usd,
        "amount_local": amount_local,
        "bank_name": payload.bank_name,
        "record": withdrawal,
    }
