from fastapi import APIRouter, Depends

from app.deps import CurrentUser, current_user
from app.pb import format_time, get_pb, PocketBase
from app.services.wallet import Wallet

router = APIRouter(prefix="/api", tags=["account"])


@router.get("/me")
async def me(user: CurrentUser = Depends(current_user), pb: PocketBase = Depends(get_pb)):
    wallet = Wallet(pb)
    code = await wallet.ensure_ref_code(user.id, user.ref_code)
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "ref_code": code,
        "plan": user.plan,
        "pro_until": format_time(user.pro_until) if user.pro_until else None,
    }
