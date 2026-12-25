"""Minimal async client for the Elli / VW ID. Charger Connect local REST API.

Auth model (verified on the device): POST /auth/login {"password": ...} returns
{access_token, refresh_token}; POST /auth/refresh {"refresh_token": ...} rotates them.
Access tokens last ~5 min, refresh tokens ~7 days. IMPORTANT: 5 failed *logins* lock
the account (PUK reset needed) — so this client never retries a rejected login.
"""
from __future__ import annotations

import asyncio
import logging
import time

import aiohttp

from .const import REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)

# Refresh the access token a bit before its real (~5 min) expiry.
_ACCESS_TTL = 240


class ElliError(Exception):
    """Generic communication error."""


class ElliAuthError(ElliError):
    """Authentication failed (bad password / rejected) — do NOT retry blindly."""


class ElliClient:
    """Talks to https://<host>/api/v1 with bearer-token auth."""

    def __init__(self, session: aiohttp.ClientSession, host: str, password: str) -> None:
        self._session = session
        self._host = host
        self._password = password
        self._base = f"https://{host}/api/v1"
        self._access: str | None = None
        self._refresh: str | None = None
        self._access_exp: float = 0.0

    # ---------- auth ----------
    async def _login(self) -> None:
        """Full login with the password. Raises ElliAuthError on rejection."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.post(
                    f"{self._base}/auth/login", json={"password": self._password}
                )
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ElliError(f"Login request failed: {err}") from err

        if resp.status in (400, 401, 403, 423):
            raise ElliAuthError(f"Login rejected (HTTP {resp.status})")
        if resp.status >= 400:
            raise ElliError(f"Login failed (HTTP {resp.status})")
        data = await resp.json(content_type=None)
        self._apply_tokens(data)

    async def _try_refresh(self) -> bool:
        """Refresh the access token. Returns False if it cannot (caller may login)."""
        if not self._refresh:
            return False
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.post(
                    f"{self._base}/auth/refresh", json={"refresh_token": self._refresh}
                )
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return False
        if resp.status >= 400:
            return False
        try:
            self._apply_tokens(await resp.json(content_type=None))
        except (aiohttp.ClientError, ValueError):
            return False
        return True

    def _apply_tokens(self, data: dict) -> None:
        if not isinstance(data, dict) or "access_token" not in data:
            raise ElliError("Auth response without access_token")
        self._access = data["access_token"]
        if data.get("refresh_token"):
            self._refresh = data["refresh_token"]
        self._access_exp = time.monotonic() + _ACCESS_TTL

    async def _ensure_token(self) -> None:
        if self._access and time.monotonic() < self._access_exp:
            return
        if await self._try_refresh():
            return
        await self._login()

    # ---------- requests ----------
    async def _request(self, method: str, path: str, json: dict | None = None):
        await self._ensure_token()
        url = f"{self._base}{path}"
        headers = {"Authorization": f"Bearer {self._access}"}
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.request(method, url, json=json, headers=headers)
            if resp.status == 401:
                # token likely expired early — refresh or login ONCE, then retry ONCE
                if not await self._try_refresh():
                    await self._login()
                headers = {"Authorization": f"Bearer {self._access}"}
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    resp = await self._session.request(method, url, json=json, headers=headers)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ElliError(f"{method} {path} failed: {err}") from err

        if resp.status in (401, 403):
            raise ElliAuthError(f"{method} {path} unauthorized (HTTP {resp.status})")
        if resp.status == 404:
            return None
        if resp.status >= 400:
            raise ElliError(f"{method} {path} failed (HTTP {resp.status})")
        if method == "GET" or resp.content_type == "application/json":
            try:
                return await resp.json(content_type=None)
            except (aiohttp.ClientError, ValueError):
                return None
        return True

    async def get(self, path: str):
        return await self._request("GET", path)

    async def post(self, path: str, json: dict | None = None):
        return await self._request("POST", path, json)

    async def put(self, path: str, json: dict | None = None):
        return await self._request("PUT", path, json)

    async def async_validate(self) -> dict:
        """Used by the config flow: login + fetch identifying system info."""
        await self._login()
        info = await self.get("/sys-information")
        if not isinstance(info, dict):
            raise ElliError("Unexpected /sys-information response")
        return info
