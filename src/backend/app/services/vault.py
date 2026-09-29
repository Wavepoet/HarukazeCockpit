"""OpenBao / HashiCorp Vault asynchronous client for zero-trust credential management."""

from __future__ import annotations

import logging
from types import TracebackType
from typing import Any, Self

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class VaultError(Exception):
    """Base exception for OpenBao/Vault operations."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class VaultConnectionError(VaultError):
    """Raised when connection to OpenBao fails or times out."""


class VaultAuthError(VaultError):
    """Raised when OpenBao authentication/token is invalid or expired."""


class VaultSecretNotFoundError(VaultError):
    """Raised when the requested secret path does not exist."""


class OpenBaoClient:
    """Asynchronous client interacting with OpenBao / Vault KV-v2 Secret Engine."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        mount_point: str | None = None,
        timeout: float | None = None,
        http_client: httpx.AsyncClient | None = None,
    ):
        self.base_url = (base_url or settings.OPENBAO_URL).rstrip("/")
        self.token = token or settings.OPENBAO_TOKEN
        self.mount_point = (mount_point or settings.OPENBAO_MOUNT_POINT).strip("/")
        self.timeout = timeout if timeout is not None else settings.OPENBAO_TIMEOUT
        self._external_client = http_client
        self._internal_client: httpx.AsyncClient | None = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._external_client is not None:
            return self._external_client
        if self._internal_client is None or self._internal_client.is_closed:
            self._internal_client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"X-Vault-Token": self.token},
            )
        return self._internal_client

    async def aclose(self) -> None:
        """Close internal HTTP client if owned."""
        if self._internal_client is not None and not self._internal_client.is_closed:
            await self._internal_client.aclose()
            self._internal_client = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    def normalize_path(self, path: str) -> str:
        """Strip leading mount_point and redundant prefixes from relative secret path."""
        clean = path.strip("/")
        # If user passed full path e.g. "secret/devices/node-01" or "secret/data/devices/node-01"
        mount_prefix = f"{self.mount_point}/"
        clean = clean.removeprefix(mount_prefix)
        clean = clean.removeprefix("data/")
        return clean

    async def write_credentials(self, path: str, data: dict[str, Any]) -> str:
        """Write secret payload into OpenBao KV-v2 engine.

        Returns:
            The normalized credential reference string (e.g. 'secret/devices/srv-01').
        """
        subpath = self.normalize_path(path)
        client = self._get_client()
        url = f"/v1/{self.mount_point}/data/{subpath}"
        payload = {"data": data}

        try:
            resp = await client.post(url, json=payload)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise VaultConnectionError(f"Failed to connect to OpenBao at {self.base_url}: {exc}") from exc
        except Exception as exc:
            raise VaultError(f"Unexpected error communicating with OpenBao: {exc}") from exc

        if resp.status_code in (401, 403):
            raise VaultAuthError(f"Vault authorization failed (HTTP {resp.status_code}): {resp.text}", resp.status_code)
        elif resp.status_code not in (200, 204):
            raise VaultError(f"Failed to write secret to {url} (HTTP {resp.status_code}): {resp.text}", resp.status_code)

        credential_ref = f"{self.mount_point}/{subpath}"
        logger.debug("Successfully saved secret to OpenBao: %s", credential_ref)
        return credential_ref

    async def read_credentials(self, path: str) -> dict[str, Any]:
        """Read secret payload from OpenBao KV-v2 engine.

        Returns:
            Extracted secret dictionary from KV-v2 `data.data`.
        """
        subpath = self.normalize_path(path)
        client = self._get_client()
        url = f"/v1/{self.mount_point}/data/{subpath}"

        try:
            resp = await client.get(url)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise VaultConnectionError(f"Failed to connect to OpenBao at {self.base_url}: {exc}") from exc
        except Exception as exc:
            raise VaultError(f"Unexpected error communicating with OpenBao: {exc}") from exc

        if resp.status_code == 404:
            raise VaultSecretNotFoundError(f"Secret not found at path: {path}", status_code=404)
        elif resp.status_code in (401, 403):
            raise VaultAuthError(f"Vault authorization failed (HTTP {resp.status_code}): {resp.text}", resp.status_code)
        elif resp.status_code != 200:
            raise VaultError(f"Failed to read secret from {url} (HTTP {resp.status_code}): {resp.text}", resp.status_code)

        try:
            body = resp.json()
            # KV-v2 nesting is body["data"]["data"]
            return body.get("data", {}).get("data", {})
        except Exception as exc:
            raise VaultError(f"Malformed JSON response from OpenBao: {exc}") from exc

    async def delete_credentials(self, path: str) -> bool:
        """Permanently delete secret metadata and all versions from KV-v2 engine."""
        subpath = self.normalize_path(path)
        client = self._get_client()
        url = f"/v1/{self.mount_point}/metadata/{subpath}"

        try:
            resp = await client.delete(url)
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise VaultConnectionError(f"Failed to connect to OpenBao at {self.base_url}: {exc}") from exc
        except Exception as exc:
            raise VaultError(f"Unexpected error communicating with OpenBao: {exc}") from exc

        if resp.status_code in (200, 204):
            return True
        elif resp.status_code == 404:
            # Already non-existent
            return True
        elif resp.status_code in (401, 403):
            raise VaultAuthError(f"Vault authorization failed (HTTP {resp.status_code}): {resp.text}", resp.status_code)
        else:
            raise VaultError(f"Failed to delete secret at {url} (HTTP {resp.status_code}): {resp.text}", resp.status_code)

    async def check_health(self) -> bool:
        """Check if OpenBao is active, initialized, and unsealed."""
        client = self._get_client()
        url = "/v1/sys/health"

        try:
            resp = await client.get(url)
            # 200 = initialized, unsealed, and active
            # 429 = unsealed and standby
            return resp.status_code in (200, 429)
        except Exception as exc:  # noqa: BLE001
            logger.warning("OpenBao health check failed: %s", exc)
            return False


# Shared default singleton factory
_default_vault_client: OpenBaoClient | None = None


def get_vault_client() -> OpenBaoClient:
    """Obtain or initialize the application-wide OpenBaoClient."""
    global _default_vault_client
    if _default_vault_client is None:
        _default_vault_client = OpenBaoClient()
    return _default_vault_client
