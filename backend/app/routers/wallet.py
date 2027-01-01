"""Wallet, subscriptions, gifts, the prize wheel, referrals and card requests."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app import domain
from app.deps import CurrentUser, current_user
from app.pb import PocketBase, format_time, get_pb, lit
from app.services.wallet import Wallet, WalletError, plan_list

router = APIRouter(prefix="/api", tags=["wallet"])


def get_wallet(pb: PocketBase = Depends(get_pb)) -> Wallet:
    return Wallet(pb)


def _raise(exc: WalletError) -> HTTPException:
    status = 409 if exc.code in {"used", "limited"} else 400
    return HTTPException(status, {"code": exc.code, **exc.extra})


class Code(BaseModel):
    code: str = Field(min_length=4, max_length=40)


class Buy(BaseModel):
    plan: str = Field(pattern="^(m|y)$")
    to: str | None = Field(default=None, max_length=120)
    coupon: str | None = Field(default=None, max_length=20)


class Send(BaseModel):
    to: str = Field(min_length=3, max_length=120)
    amount: int = Field(ge=1, le=1_000_000_000)


class Referral(BaseModel):
    code: str = Field(min_length=4, max_length=12)


class CardRequest(BaseModel):
    plan: str = Field(pattern="^(m|y)$")


@router.get("/wallet")
async def my_wallet(user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    now = datetime.now(timezone.utc)
    ledger = await wallet.ledger(user.id)
    balance = sum(int(r["amount"]) for r in ledger)
    streak_days = await _streak(wallet, user.id, now)
    last = await wallet.last_spin_at(user.id)
    can_spin = domain.can_spin(last, now, streak_days)
    return {
        "balance": balance,
        "ledger": [{"reason": r["reason"], "amount": int(r["amount"]), "created": r["created"]} for r in ledger[:60]],
        "coupons": await wallet.coupons(user.id),
        "referral": {"code": await wallet.ensure_ref_code(user.id, user.ref_code), **(await wallet.referral_summary(user.id))},
        "plans": plan_list(),
        "wheel": [{"label": s["label"], "percent": s["percent"]} for s in domain.WHEEL],
        "spin": {
            "streak": streak_days,
            "need_streak": domain.SPIN_STREAK_DAYS,
            "can_spin": can_spin,
            "next_at": format_time(domain.next_spin_at(last)) if last else None,
        },
        "subscription": {
            "plan": user.plan,
            "until": format_time(user.pro_until) if user.pro_until else None,
            "active": bool(user.pro_until and user.pro_until > now),
        },
    }


async def _streak(wallet: Wallet, user_id: str, now: datetime) -> int:
    rows = await wallet.pb.list_records("activity", filter=f"user = {lit(user_id)}", admin=True)
    active = {r["day"] for r in rows if int(r["points"] or 0) > 0}
    return domain.streak(active, domain.tehran_day(now))


@router.post("/wallet/redeem")
async def redeem(body: Code, user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    try:
        amount = await wallet.redeem_code(user.id, body.code)
    except WalletError as exc:
        raise _raise(exc)
    return {"added": amount, "balance": await wallet.balance(user.id)}


@router.post("/wallet/buy")
async def buy(body: Buy, user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    try:
        return await wallet.buy_plan(user.id, body.plan, body.to, body.coupon)
    except WalletError as exc:
        raise _raise(exc)


@router.post("/wallet/send")
async def send(body: Send, user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    try:
        return await wallet.send(user.id, body.to, body.amount)
    except WalletError as exc:
        raise _raise(exc)


@router.post("/wallet/spin")
async def spin(user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    streak_days = await _streak(wallet, user.id, datetime.now(timezone.utc))
    try:
        return await wallet.spin(user.id, streak_days)
    except WalletError as exc:
        raise _raise(exc)


@router.post("/referrals/claim")
async def claim_referral(
    body: Referral,
    request: Request,
    user: CurrentUser = Depends(current_user),
    wallet: Wallet = Depends(get_wallet),
):
    """Links the signed-in user to the friend who invited them. Only once per account."""
    record = await wallet.pb.get("users", user.id, admin=True)
    if record.get("referred_by"):
        raise HTTPException(409, {"code": "already"})
    ip = request.client.host if request.client else "unknown"
    try:
        return await wallet.apply_referral(user.id, body.code, ip)
    except WalletError as exc:
        raise _raise(exc)


@router.post("/wallet/card-request")
async def card_request(body: CardRequest, user: CurrentUser = Depends(current_user), wallet: Wallet = Depends(get_wallet)):
    """A card payment waits here until an admin approves it."""
    amount = domain.price_for(body.plan)
    row = await wallet.pb.create(
        "card_requests", {"user": user.id, "plan": body.plan, "amount": amount, "status": "pending"}
    )
    return {"id": row["id"], "status": row["status"], "amount": amount}
