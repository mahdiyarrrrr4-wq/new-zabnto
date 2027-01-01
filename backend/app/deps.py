from dataclasses import dataclass
from datetime import datetime

from fastapi import Depends, Header, HTTPException, status

from app.pb import PocketBase, PocketBaseError, get_pb, parse_time


@dataclass
class CurrentUser:
    id: str
    email: str
    name: str
    phone: str
    role: str
    ref_code: str
    pro_until: datetime | None
    plan: str
    token: str

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"


async def current_user(
    authorization: str | None = Header(default=None),
    pb: PocketBase = Depends(get_pb),
) -> CurrentUser:
    """Checks the PocketBase user token sent as `Authorization: Bearer <token>`."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "login required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        data = await pb.request("POST", "/api/collections/users/auth-refresh", token=token)
    except PocketBaseError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session expired")
    rec = data["record"]
    return CurrentUser(
        id=rec["id"],
        email=rec.get("email", ""),
        name=rec.get("name", ""),
        phone=rec.get("phone", ""),
        role=rec.get("role", "user"),
        ref_code=rec.get("ref_code", ""),
        pro_until=parse_time(rec.get("pro_until")),
        plan=rec.get("plan", ""),
        token=data["token"],
    )


async def require_admin(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not user.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admins only")
    return user
