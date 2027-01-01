from fastapi import APIRouter, Depends

from app.deps import CurrentUser, current_user
from app.pb import PocketBase, get_pb

router = APIRouter(prefix="/api/wallet", tags=["wallet"])


@router.get("")
async def my_wallet(
    user: CurrentUser = Depends(current_user),
    pb: PocketBase = Depends(get_pb),
):
    """Balance and recent ledger entries (toman). Written only by the server."""
    entries = await pb.list_records(
        "wallet_entries",
        filter=f'user = "{user.id}"',
        sort="-created",
        admin=True,
    )
    balance = sum(int(e["amount"]) for e in entries)
    return {
        "balance": balance,
        "entries": [
            {"reason": e["reason"], "amount": int(e["amount"]), "created": e["created"]}
            for e in entries[:50]
        ],
    }
