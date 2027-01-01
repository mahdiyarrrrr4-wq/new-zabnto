from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from app.pb import PocketBase, PocketBaseError, get_pb


@dataclass
class CurrentUser:
    id: str
    email: str
    name: str
    token: str


async def current_user(
    authorization: str | None = Header(default=None),
    pb: PocketBase = Depends(get_pb),
) -> CurrentUser:
    """Checks the PocketBase user token sent as `Authorization: Bearer <token>`."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "login required")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        # auth-refresh validates the token and returns the user record.
        data = await pb.request("POST", "/api/collections/users/auth-refresh", token=token)
    except PocketBaseError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session expired")
    record = data["record"]
    return CurrentUser(
        id=record["id"],
        email=record.get("email", ""),
        name=record.get("name", ""),
        token=data["token"],
    )
