"""Minimal async client for the Elli / VW ID. Charger Connect local REST API.

Auth model (verified on the device): POST /auth/login {"password": ...} returns
{access_token, refresh_token}; POST /auth/refresh {"refresh_token": ...} rotates them.
Access tokens last ~5 min, refresh tokens ~7 days. IMPORTANT: 5 failed *logins* lock
the account (PUK reset needed) — so after one rejected login this client refuses to send
another. Reauth reloads the config entry, which creates a fresh client.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time

import aiohttp

from .const import REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)

# Refresh the access token a bit before its real (~5 min) expiry.
_ACCESS_TTL = 240
PASSWORD_TIMEOUT = 30


class ElliError(Exception):
    """Generic communication error."""


class ElliConnectionError(ElliError):
    """No answer. Whether the wallbox carried out the request is unknown."""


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
        self._login_rejected = False
        # What the wallbox said to the last command: status and body. None: no answer, or nothing sent.
        self.last_reply: dict | None = None
        # Serialises login/refresh so parallel requests cannot each send a login.
        self._auth_lock = asyncio.Lock()

    @property
    def login_rejected(self) -> bool:
        """The wallbox refused the password; no further login is sent."""
        return self._login_rejected

    # ---------- auth ----------
    async def _login(self) -> None:
        """Full login with the password. Raises ElliAuthError on rejection."""
        if self._login_rejected:
            raise ElliAuthError("Password was already rejected; not trying again")
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.post(
                    f"{self._base}/auth/login", json={"password": self._password}
                )
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ElliConnectionError(f"Login request failed: {err}") from err

        if resp.status in (400, 401, 403, 423):
            self._login_rejected = True
            raise ElliAuthError(f"Login rejected (HTTP {resp.status})")
        if resp.status >= 400:
            raise ElliError(f"Login failed (HTTP {resp.status})")
        try:
            data = await resp.json(content_type=None)
        except (aiohttp.ClientError, ValueError) as err:
            raise ElliError(f"Invalid login response: {err}") from err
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

    async def _ensure_token(self, rejected: str | None = None) -> str:
        """Return a usable access token, replacing the one the box just rejected."""
        async with self._auth_lock:
            if (
                self._access
                and self._access != rejected
                and time.monotonic() < self._access_exp
            ):
                return self._access
            if not await self._try_refresh():
                await self._login()
            return self._access

    # ---------- requests ----------
    async def _request(
        self, method: str, path: str, json: dict | None = None, timeout: float = REQUEST_TIMEOUT
    ):
        if method != "GET":
            self.last_reply = None
        token = await self._ensure_token()
        url = f"{self._base}{path}"
        headers = {"Authorization": f"Bearer {token}"}
        try:
            async with asyncio.timeout(timeout):
                resp = await self._session.request(method, url, json=json, headers=headers)
            if resp.status == 401:
                # token likely expired early — refresh or login ONCE, then retry ONCE
                token = await self._ensure_token(rejected=token)
                headers = {"Authorization": f"Bearer {token}"}
                async with asyncio.timeout(timeout):
                    resp = await self._session.request(method, url, json=json, headers=headers)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise ElliConnectionError(f"{method} {path} failed: {err}") from err

        if method != "GET":
            try:
                async with asyncio.timeout(timeout):
                    self.last_reply = {"status": resp.status, "answer": await resp.json(content_type=None)}
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                self.last_reply = {"status": resp.status, "answer": None}

        if resp.status in (401, 403):
            raise ElliAuthError(f"{method} {path} unauthorized (HTTP {resp.status})")
        if resp.status == 404 and method == "GET":  # a command that does not exist must not look successful
            return None
        if resp.status >= 400:
            raise ElliError(f"{method} {path} failed (HTTP {resp.status})")
        if method == "GET" or resp.content_type == "application/json":
            try:
                return await resp.json(content_type=None)
            except (aiohttp.ClientError, ValueError):
                return None
        return True

    async def get(self, path: str, timeout: float = REQUEST_TIMEOUT):
        return await self._request("GET", path, timeout=timeout)

    async def post(self, path: str, json: dict | None = None, timeout: float = REQUEST_TIMEOUT):
        return await self._request("POST", path, json, timeout)

    async def put(self, path: str, json: dict | None = None, timeout: float = REQUEST_TIMEOUT):
        return await self._request("PUT", path, json, timeout)

    async def async_answers_at(self, host: str, serial: str | None) -> bool:
        """Whether this wallbox is now reachable at another address. Never logs in, so it costs no attempt."""
        if not self._access:
            return False
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.get(
                    f"https://{host}/api/v1/sys-information",
                    headers={"Authorization": f"Bearer {self._access}"},
                )
                info = await resp.json(content_type=None) if resp.status == 200 else None
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            return False
        return isinstance(info, dict) and info.get("commboard_serial_number") == serial

    async def async_change_password(self, new: str) -> None:
        """Set another password. Sent once only: a repeated one would hold an old password that is no longer right."""
        token = await self._ensure_token()
        async with self._auth_lock:  # no login may go out with the old password meanwhile
            try:
                async with asyncio.timeout(PASSWORD_TIMEOUT):
                    resp = await self._session.put(
                        f"{self._base}/auth/password",
                        json={"old_password": self._password, "new_password": new},
                        headers={"Authorization": f"Bearer {token}"},
                    )
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                raise ElliConnectionError("No answer to the new password") from err
            if resp.status >= 400:
                raise ElliError(f"New password refused (HTTP {resp.status})")
            self._password = new

    async def async_password_is(self, password: str) -> bool:
        """Whether the wallbox takes this password, with one login. If so, it is used from now on."""
        async with self._auth_lock:
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    resp = await self._session.post(f"{self._base}/auth/login", json={"password": password})
                data = await resp.json(content_type=None) if resp.status < 400 else None
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
                raise ElliConnectionError("Login request failed") from err
            if resp.status >= 500:
                raise ElliConnectionError(f"Login failed (HTTP {resp.status})")
            if data is None:
                return False
            self._apply_tokens(data)
            self._password = password
            return True

    async def async_probe(self, path: str) -> dict:
        """What an endpoint nobody has seen yet answers. Reads only and never logs in, so it costs no attempt."""
        if not self._access or time.monotonic() >= self._access_exp:
            return {"path": path, "status": None}
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                resp = await self._session.get(f"{self._base}{path}", headers={"Authorization": f"Bearer {self._access}"})
                text = await resp.text() if resp.status == 200 else ""
        except (aiohttp.ClientError, asyncio.TimeoutError, UnicodeDecodeError):
            return {"path": path, "status": "no answer"}
        try:
            answer = json.loads(text) if text else None
        except ValueError:
            answer = text
        return {"path": path, "status": resp.status, "answer": answer}

    async def async_validate(self) -> dict:
        """Used by the config flow: login + fetch identifying system info."""
        await self._login()
        info = await self.get("/sys-information")
        if not isinstance(info, dict):
            raise ElliError("Unexpected /sys-information response")
        return info
