"""Thin async client for PocketBase's REST API.

The API never stores data itself: PocketBase is the database and the user store.
Read-only public data uses no token. Anything the server must write as a trusted
party (wallet, progress) uses the admin token, which is fetched once and refreshed
when it expires.
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.config import get_settings


class PocketBaseError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class PocketBase:
    def __init__(self, base_url: str, client: httpx.AsyncClient | None = None):
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.AsyncClient(timeout=10.0)
        self._admin_token: str | None = None
        self._lock = asyncio.Lock()

    async def _admin(self) -> str:
        if self._admin_token:
            return self._admin_token
        async with self._lock:
            if self._admin_token:
                return self._admin_token
            settings = get_settings()
            r = await self._client.post(
                f"{self.base_url}/api/collections/_superusers/auth-with-password",
                json={
                    "identity": settings.pocketbase_admin_email,
                    "password": settings.pocketbase_admin_password,
                },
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
    ) -> Any:
        headers = {}
        if admin:
            headers["Authorization"] = await self._admin()
        elif token:
            headers["Authorization"] = token
        r = await self._client.request(
            method,
            f"{self.base_url}{path}",
            headers=headers,
            params=params,
            json=json,
        )
        if r.status_code == 401 and admin:
            # Admin token expired: fetch a fresh one and retry once.
            self._admin_token = None
            return await self.request(method, path, admin=True, params=params, json=json)
        if r.status_code >= 400:
            raise PocketBaseError(r.status_code, r.text[:300])
        return r.json() if r.content else None

    async def list_records(
        self,
        collection: str,
        *,
        filter: str = "",
        sort: str = "",
        per_page: int = 200,
        admin: bool = False,
        token: str | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch every page of a collection."""
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            params: dict[str, Any] = {"page": page, "perPage": per_page}
            if filter:
                params["filter"] = filter
            if sort:
                params["sort"] = sort
            data = await self.request(
                "GET",
                f"/api/collections/{collection}/records",
                params=params,
                admin=admin,
                token=token,
            )
            items.extend(data["items"])
            if page >= data["totalPages"]:
                return items
            page += 1


_pb: PocketBase | None = None


def get_pb() -> PocketBase:
    global _pb
    if _pb is None:
        _pb = PocketBase(get_settings().pocketbase_url)
    return _pb
