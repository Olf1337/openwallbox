"""Token handling, above all: never send a second login after a rejected one."""
import asyncio

import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from custom_components.openwallbox.api import ElliAuthError, ElliClient, ElliError

from .conftest import BASE, HOST, count


@pytest.fixture
async def client(hass, aioclient_mock):
    return ElliClient(async_get_clientsession(hass), HOST, "secret")


@pytest.mark.parametrize("status", [400, 401, 403, 423])
async def test_rejected_login_is_never_repeated(client, aioclient_mock, status):
    aioclient_mock.post(f"{BASE}/auth/login", status=status)
    results = await asyncio.gather(
        *(client.get("/software") for _ in range(6)), return_exceptions=True
    )
    assert all(isinstance(r, ElliAuthError) for r in results)
    assert count(aioclient_mock, "/auth/login") == 1


async def test_server_error_does_not_block_later_login(client, aioclient_mock):
    aioclient_mock.post(f"{BASE}/auth/login", status=500)
    with pytest.raises(ElliError):
        await client.get("/software")
    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{BASE}/auth/login", json={"access_token": "a1"})
    aioclient_mock.get(f"{BASE}/software", json={"version": "1"})
    assert await client.get("/software") == {"version": "1"}


async def test_parallel_requests_share_one_login(client, box):
    await asyncio.gather(*(client.get("/software") for _ in range(5)))
    assert count(box, "/auth/login") == 1


async def test_expired_token_is_refreshed_without_login(client, box):
    await client.get("/software")
    client._access_exp = 0
    box.post(f"{BASE}/auth/refresh", json={"access_token": "a2", "refresh_token": "r2"})
    await client.get("/software")
    assert count(box, "/auth/refresh") == 1
    assert count(box, "/auth/login") == 1
    assert box.mock_calls[-1][3]["Authorization"] == "Bearer a2"


async def test_unauthorized_request_is_retried_once(client, aioclient_mock):
    aioclient_mock.post(
        f"{BASE}/auth/login", json={"access_token": "a1", "refresh_token": "r1"}
    )
    aioclient_mock.post(f"{BASE}/auth/refresh", json={"access_token": "a2"})
    aioclient_mock.get(f"{BASE}/software", status=401)
    with pytest.raises(ElliAuthError):
        await client.get("/software")
    assert count(aioclient_mock, "/software") == 2
    assert count(aioclient_mock, "/auth/login") == 1


async def test_missing_endpoint_returns_none(client, box):
    box.get(f"{BASE}/nope", status=404)
    assert await client.get("/nope") is None
