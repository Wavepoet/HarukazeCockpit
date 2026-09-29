"""Unit tests for OpenBaoClient using httpx mock transports."""

import httpx
import pytest

from app.services.vault import (
    OpenBaoClient,
    VaultAuthError,
    VaultConnectionError,
    VaultSecretNotFoundError,
)


@pytest.mark.asyncio
async def test_vault_path_normalization():
    client = OpenBaoClient(mount_point="secret")
    assert client.normalize_path("devices/node-01") == "devices/node-01"
    assert client.normalize_path("/secret/devices/node-01") == "devices/node-01"
    assert client.normalize_path("secret/data/devices/node-01") == "devices/node-01"


@pytest.mark.asyncio
async def test_vault_write_and_read_success():
    fake_storage = {}

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url_path = request.url.path
        if request.method == "POST" and url_path == "/v1/secret/data/devices/node-01":
            import json

            data = json.loads(request.content)
            fake_storage["devices/node-01"] = data["data"]
            return httpx.Response(200, json={"data": {"version": 1}})
        elif request.method == "GET" and url_path == "/v1/secret/data/devices/node-01":
            if "devices/node-01" in fake_storage:
                return httpx.Response(
                    200,
                    json={"data": {"data": fake_storage["devices/node-01"]}},
                )
            return httpx.Response(404, json={"errors": []})
        return httpx.Response(400)

    transport = httpx.MockTransport(mock_handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://testvault:8200") as http_client:
        client = OpenBaoClient(base_url="http://testvault:8200", http_client=http_client)
        ref = await client.write_credentials("devices/node-01", {"username": "admin", "password": "xyz"})
        assert ref == "secret/devices/node-01"

        creds = await client.read_credentials("secret/devices/node-01")
        assert creds == {"username": "admin", "password": "xyz"}


@pytest.mark.asyncio
async def test_vault_secret_not_found():
    def mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"errors": []})

    transport = httpx.MockTransport(mock_handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://testvault:8200") as http_client:
        client = OpenBaoClient(base_url="http://testvault:8200", http_client=http_client)
        with pytest.raises(VaultSecretNotFoundError):
            await client.read_credentials("devices/non-existent")


@pytest.mark.asyncio
async def test_vault_auth_error():
    def mock_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"errors": ["permission denied"]})

    transport = httpx.MockTransport(mock_handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://testvault:8200") as http_client:
        client = OpenBaoClient(base_url="http://testvault:8200", http_client=http_client)
        with pytest.raises(VaultAuthError):
            await client.read_credentials("devices/forbidden")


@pytest.mark.asyncio
async def test_vault_health_check():
    def mock_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/sys/health":
            return httpx.Response(200, json={"initialized": True, "sealed": False})
        return httpx.Response(400)

    transport = httpx.MockTransport(mock_handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://testvault:8200") as http_client:
        client = OpenBaoClient(base_url="http://testvault:8200", http_client=http_client)
        is_healthy = await client.check_health()
        assert is_healthy is True
