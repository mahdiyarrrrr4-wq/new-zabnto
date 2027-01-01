"""Async client for PocketBase's REST API.

PocketBase is the database and the user store. Public content is read without a
token. Personal and money data is read and written with the superuser token, which
is fetched once and refreshed when it expires.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import httpx

from app.config import get_settings


class PocketBaseError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def lit(value: Any) -> str:
    """A safe PocketBase filter literal: a double-quoted string with escapes."""
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def parse_time(value: str | None) -> datetime | None:
    """PocketBase timestamps look like '2027-01-01 17:55:42.574Z'."""
    if not value:
        return None
    return datetime.strptime(value[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)


def format_time(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.000Z")


class PocketBase:
    def __init__(self, base_url: str, client: httpx.AsyncClient | None = None):
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.AsyncClient(timeout=15.0)
        self._admin_token: str | None = None
        self._admin_lock = asyncio.Lock()
        self._user_locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    def user_lock(self, user_id: str) -> asyncio.Lock:
        """Serialises money operations for one user within this process."""
        return self._user_locks[user_id]

    async def _admin(self) -> str:
        if self._admin_token:
            return self._admin_token
        async with self._admin_lock:
            if self._admin_token:
                return self._admin_token
            settings = get_settings()
            r = await self._client.post(
                f"{self.base_url}/api/collections/_superusers/auth-with-password",
                json={"identity": settings.pocketbase_admin_email, "password": settings.pocketbase_admin_password},
            )
            if r.status_code != 200:
                raise PocketBaseError(502, "PocketBase admin login failed")
            self._admin_token = r.json()["token"]
            return self._admin_token

    async def request(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        admin: bool = False,
        params: dict[str, Any] | None = None,
        json: Any = None,
        _retry: bool = True,
    ) -> Any:
        headers: dict[str, str] = {}
        if admin:
            headers["Authorization"] = await self._admin()
        elif token:
            headers["Authorization"] = token
        r = await self._client.request(method, f"{self.base_url}{path}", headers=headers, params=params, json=json)
        if r.status_code == 401 and admin and _retry:
            self._admin_token = None
            return await self.request(method, path, admin=True, params=params, json=json, _retry=False)
        if r.status_code >= 400:
            raise PocketBaseError(r.status_code, r.text[:300])
        return r.json() if r.content else None

    async def list_records(
        self,
        collection: str,
        *,
        filter: str = "",
        sort: str = "",
        admin: bool = False,
        token: str | None = None,
        per_page: int = 200,
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            params: dict[str, Any] = {"page": page, "perPage": per_page}
            if filter:
                params["filter"] = filter
            if sort:
                params["sort"] = sort
            data = await self.request(
                "GET", f"/api/collections/{collection}/records", params=params, admin=admin, token=token
            )
            items.extend(data["items"])
            if page >= data["totalPages"]:
                return items
            page += 1

    async def first(self, collection: str, filter: str, *, admin: bool = False) -> dict[str, Any] | None:
        data = await self.request(
            "GET",
            f"/api/collections/{collection}/records",
            params={"page": 1, "perPage": 1, "filter": filter},
            admin=admin,
        )
        return data["items"][0] if data["items"] else None

    async def get(self, collection: str, record_id: str, *, admin: bool = False, token: str | None = None):
        return await self.request("GET", f"/api/collections/{collection}/records/{record_id}", admin=admin, token=token)

    async def create(self, collection: str, body: dict[str, Any], *, admin: bool = True) -> dict[str, Any]:
        return await self.request("POST", f"/api/collections/{collection}/records", admin=admin, json=body)

    async def update(self, collection: str, record_id: str, body: dict[str, Any], *, admin: bool = True) -> dict[str, Any]:
        return await self.request("PATCH", f"/api/collections/{collection}/records/{record_id}", admin=admin, json=body)

    async def count(self, collection: str, filter: str = "", *, admin: bool = True) -> int:
        params: dict[str, Any] = {"page": 1, "perPage": 1}
        if filter:
            params["filter"] = filter
        data = await self.request("GET", f"/api/collections/{collection}/records", params=params, admin=admin)
        return int(data["totalItems"])


_pb: PocketBase | None = None


def get_pb() -> PocketBase:
    global _pb
    if _pb is None:
        _pb = PocketBase(get_settings().pocketbase_url)
    return _pb
