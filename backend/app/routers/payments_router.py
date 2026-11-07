import random
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlmodel import Session, select

from ..auth import get_current_user
from ..database import get_session
from ..models import Chapter, ChapterUnlock, CommerceOrder, MangalaProfile, User, Work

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


class WithdrawRequest(BaseModel):
    amount_usd: float
    bank_name: str = "Banco Atlántida (HN)"


@router.post("/checkout")
def process_checkout(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M10: Procesa compra de Tokens, Pre-orden Física (Balam Escrow 100 copias), Merch Oficial o Pass."""
    folio = f"#ML-{random.randint(10000, 99999)}"
    total_hnl = round(payload.total_usd * 24.75, 2)
    escrow_status = "HELD_ESCROW" if payload.order_category == "WINNER_PRESALE" else "COMPLETED"

    if payload.order_category == "TOKENS":
        current_user.token_balance += payload.tokens_to_add
    elif payload.order_category == "PASS":
        current_user.has_mangala_pass = True
        current_user.token_balance += 80
    elif payload.order_category == "WINNER_PRESALE":
        work = session.get(Work, payload.work_id)
        if work and work.is_tournament_winner:
            work.presale_reserved_copies = min(
                work.presale_goal_copies, work.presale_reserved_copies + 1
            )
            session.add(work)

    order = CommerceOrder(
        user_id=current_user.id,
        receipt_folio=folio,
        order_category=payload.order_category,
        item_description=payload.item_description,
        payment_method=payload.payment_method,
        total_usd=payload.total_usd,
        total_hnl=total_hnl,
        tokens_added=payload.tokens_to_add if payload.order_category == "TOKENS" else 0,
        escrow_status=escrow_status,
    )
    session.add(current_user)
    session.add(order)
    session.commit()
    session.refresh(current_user)
    session.refresh(order)

    return {
        "status": "approved",
        "receipt_folio": order.receipt_folio,
        "escrow_status": order.escrow_status,
        "new_token_balance": current_user.token_balance,
        "order": order,
    }


@router.post("/chapters/{chapter_id}/unlock")
def unlock_chapter_with_tokens(
    chapter_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """M4 / M11: Desbloquea el próximo capítulo con 15 Tokens (70% neto para el Mangala o Smart Split)."""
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
    session.add(current_user)
    session.add(unlock)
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
    """W6: Resumen financiero del Mangala (Tokens 70%, Propinas 90%, Merch y Pre-orden Escrow)."""
    profile = session.exec(
        select(MangalaProfile).where(MangalaProfile.user_id == current_user.id)
    ).first()
    works = session.exec(select(Work)).all()
    return {
        "profile": profile,
        "available_usd": profile.available_balance_usd if profile else 642.50,
        "available_hnl": round((profile.available_balance_usd if profile else 642.50) * 24.75, 2),
        "revenue_split": {
            "chapter_tokens_70pct_usd": 385.00,
            "reader_tips_90pct_usd": 92.50,
            "official_merch_royalties_usd": 165.00,
        },
        "works_presale_escrow": [
            {
                "work_id": w.id,
                "title": w.title,
                "reserved_copies": w.presale_reserved_copies,
                "goal_copies": w.presale_goal_copies,
                "escrow_held_usd": round(w.presale_reserved_copies * w.presale_unit_price_usd, 2),
            }
            for w in works
            if w.is_tournament_winner
        ],
    }


@router.post("/studio/withdraw")
def request_local_bank_withdrawal(
    payload: WithdrawRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """W6: Solicita transferencia de regalías a banco local centroamericano."""
    folio = f"#ML-HN-{random.randint(10000, 99999)}"
    return {
        "status": "processing",
        "withdrawal_folio": folio,
        "amount_usd": payload.amount_usd,
        "amount_hnl": round(payload.amount_usd * 24.75, 2),
        "bank_name": payload.bank_name,
        "estimated_arrival": "24-48 horas hábiles",
    }
