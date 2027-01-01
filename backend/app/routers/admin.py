"""Admin panel API. Every route needs a user with role = admin."""

import secrets
import string

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.deps import CurrentUser, require_admin
from app.pb import PocketBase, get_pb, lit
from app.services.wallet import Wallet, WalletError

router = APIRouter(prefix="/api/admin", tags=["admin"])

_CODE_ALPHABET = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"


def get_wallet(pb: PocketBase = Depends(get_pb)) -> Wallet:
    return Wallet(pb)


class Adjust(BaseModel):
    user: str = Field(min_length=3, max_length=120)
    amount: int = Field(ge=-1_000_000_000, le=1_000_000_000)
    reason: str = Field(default="شارژ توسط مدیر", max_length=120)


class NewCodes(BaseModel):
    amount: int = Field(ge=1000, le=1_000_000_000)
    count: int = Field(default=1, ge=1, le=50)
    note: str = Field(default="", max_length=100)


class Decision(BaseModel):
    approve: bool


@router.get("/overview")
async def overview(_: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb)):
    purchases = await pb.list_records("purchases", sort="-created", admin=True)
    return {
        "members": await pb.count("users"),
        "purchases": len(purchases),
        "revenue": sum(int(p["amount"]) for p in purchases),
        "pending_card_requests": await pb.count("card_requests", "status = \"pending\""),
        "unused_codes": await pb.count("charge_codes", "used_at = \"\""),
    }


@router.get("/purchases")
async def purchases(limit: int = Query(default=100, ge=1, le=500), _: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb)):
    rows = await pb.list_records("purchases", sort="-created", admin=True)
    out = []
    for p in rows[:limit]:
        buyer = await pb.get("users", p["user"], admin=True)
        out.append(
            {
                "id": p["id"],
                "created": p["created"],
                "buyer": buyer.get("name") or buyer.get("email"),
                "plan": p["plan"],
                "days": p["days"],
                "amount": int(p["amount"]),
                "via": p["via"],
                "discount": int(p.get("discount") or 0),
            }
        )
    return out


@router.get("/users")
async def users(q: str = Query(default="", max_length=120), _: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb), wallet: Wallet = Depends(get_wallet)):
    if q.strip():
        needle = lit(q.strip())
        rows = await pb.list_records("users", filter=f"email ~ {needle} || name ~ {needle} || phone ~ {needle} || ref_code = {needle}", sort="-created", admin=True)
    else:
        rows = await pb.list_records("users", sort="-created", admin=True)
    out = []
    for u in rows[:100]:
        out.append(
            {
                "id": u["id"],
                "name": u.get("name", ""),
                "email": u.get("email", ""),
                "phone": u.get("phone", ""),
                "role": u.get("role", "user"),
                "plan": u.get("plan", ""),
                "pro_until": u.get("pro_until") or None,
                "balance": await wallet.balance(u["id"]),
            }
        )
    return out


@router.post("/wallet")
async def adjust_wallet(body: Adjust, _: CurrentUser = Depends(require_admin), wallet: Wallet = Depends(get_wallet)):
    target = await wallet.find_user(body.user)
    if target is None:
        raise HTTPException(404, {"code": "no_user"})
    async with wallet.pb.user_lock(target["id"]):
        await wallet.post(target["id"], body.amount, body.reason)
    return {"user": target.get("name") or target.get("email"), "balance": await wallet.balance(target["id"])}


@router.get("/codes")
async def codes(_: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb)):
    rows = await pb.list_records("charge_codes", admin=True)
    return [
        {"code": c["code"], "amount": int(c["amount"]), "note": c.get("note", ""), "used_at": c.get("used_at") or None}
        for c in rows[:200]
    ]


@router.post("/codes")
async def make_codes(body: NewCodes, _: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb)):
    created = []
    for _i in range(body.count):
        for _try in range(5):
            code = "W" + "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))
            if await pb.first("charge_codes", f"code = {lit(code)}", admin=True) is None:
                await pb.create("charge_codes", {"code": code, "amount": body.amount, "note": body.note})
                created.append(code)
                break
    return {"codes": created, "amount": body.amount}


@router.get("/card-requests")
async def card_requests(_: CurrentUser = Depends(require_admin), pb: PocketBase = Depends(get_pb)):
    rows = await pb.list_records("card_requests", sort="-created", admin=True)
    out = []
    for r in rows[:200]:
        buyer = await pb.get("users", r["user"], admin=True)
        out.append({"id": r["id"], "created": r["created"], "buyer": buyer.get("name") or buyer.get("email"), "plan": r["plan"], "amount": int(r["amount"]), "status": r["status"]})
    return out


@router.post("/card-requests/{request_id}")
async def decide_card_request(
    request_id: str,
    body: Decision,
    _: CurrentUser = Depends(require_admin),
    pb: PocketBase = Depends(get_pb),
    wallet: Wallet = Depends(get_wallet),
):
    req = await pb.get("card_requests", request_id, admin=True)
    if req["status"] != "pending":
        raise HTTPException(409, {"code": "decided"})
    if not body.approve:
        await pb.update("card_requests", request_id, {"status": "rejected"})
        return {"status": "rejected"}
    try:
        until, reward = await wallet.grant_plan(
            req["user"], req["plan"], buyer_id=req["user"], paid=int(req["amount"]), via="card"
        )
    except WalletError as exc:
        raise HTTPException(400, {"code": exc.code})
    await pb.update("card_requests", request_id, {"status": "approved"})
    return {"status": "approved", "until": until.isoformat(), "referral_reward": reward}
