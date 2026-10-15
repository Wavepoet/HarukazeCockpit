"""OpenBao / HashiCorp Vault automated initialization, unsealing, and token provisioning."""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from app.core.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("init_vault")


def find_key_file() -> Path:
    """Find or create path for storing unseal keys securely."""
    # Check data/storage/openbao directory
    current = Path(__file__).resolve().parent
    for parent in [current, *current.parents]:
        openbao_dir = parent / "data" / "storage" / "openbao"
        if openbao_dir.is_dir():
            return openbao_dir / ".vault_keys.json"

    fallback = Path.cwd() / "data" / "storage" / "openbao"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback / ".vault_keys.json"


def save_key_file(key_file: Path, data: dict[str, Any]) -> None:
    """Save unseal keys and root tokens with strict 0600 permissions."""
    key_file.parent.mkdir(parents=True, exist_ok=True)
    with open(key_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    try:
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    logger.info("Saved Vault security keys to %s", key_file)


def load_key_file(key_file: Path) -> dict[str, Any] | None:
    """Load previously saved unseal keys."""
    if not key_file.is_file():
        return None
    try:
        with open(key_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:
        logger.warning("Failed loading %s: %s", key_file, exc)
        return None


def ensure_openbao_ready(max_retries: int = 30, retry_interval: float = 1.0) -> bool:
    """Poll OpenBao, initialize if needed, unseal, mount kv-v2, and ensure root_token_dev."""
    base_url = settings.OPENBAO_URL.rstrip("/")
    dev_token = settings.OPENBAO_TOKEN or "root_token_dev"
    key_file = find_key_file()

    logger.info("Checking OpenBao status at %s...", base_url)

    client = httpx.Client(base_url=base_url, timeout=5.0)
    connected = False

    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get("/v1/sys/health")
            connected = True
            break
        except (httpx.ConnectError, httpx.TimeoutException):
            logger.debug("Waiting for OpenBao connection (attempt %d/%d)...", attempt, max_retries)
            time.sleep(retry_interval)

    if not connected:
        logger.error("Could not connect to OpenBao at %s after %d retries.", base_url, max_retries)
        return False

    # Check health response
    # 200 = active & unsealed; 429 = standby & unsealed; 501 = not initialized; 503 = sealed
    health_resp = client.get("/v1/sys/health")
    status_code = health_resp.status_code
    health_json = health_resp.json() if health_resp.headers.get("content-type", "").startswith("application/json") else {}

    is_initialized = health_json.get("initialized", status_code != 501)
    is_sealed = health_json.get("sealed", status_code == 503)

    saved_keys = load_key_file(key_file) or {}

    # Case 1: Uninitialized
    if not is_initialized or status_code == 501:
        logger.info("OpenBao is uninitialized. Initializing storage backend...")
        init_resp = client.post("/v1/sys/init", json={"secret_shares": 1, "secret_threshold": 1})
        if init_resp.status_code != 200:
            logger.error("Initialization failed: %s", init_resp.text)
            return False

        init_data = init_resp.json()
        unseal_key = init_data["keys_base64"][0]
        root_token = init_data["root_token"]

        saved_keys = {
            "unseal_key": unseal_key,
            "root_token": root_token,
            "dev_token": dev_token,
            "initialized_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_key_file(key_file, saved_keys)

        # Unseal
        logger.info("Unsealing OpenBao after initialization...")
        client.post("/v1/sys/unseal", json={"key": unseal_key})
        is_sealed = False

    # Case 2: Initialized but Sealed
    if is_sealed or status_code == 503:
        logger.info("OpenBao is sealed. Attempting automatic unseal...")
        unseal_key = saved_keys.get("unseal_key")
        if not unseal_key:
            logger.error("Vault is sealed but no unseal key found in %s!", key_file)
            return False

        unseal_resp = client.post("/v1/sys/unseal", json={"key": unseal_key})
        if unseal_resp.status_code != 200:
            logger.error("Failed to unseal OpenBao: %s", unseal_resp.text)
            return False
        logger.info("OpenBao successfully unsealed!")

    # Verify unsealed status
    verify_resp = client.get("/v1/sys/health")
    if verify_resp.status_code not in (200, 429):
        logger.error("OpenBao still not healthy after unseal (HTTP %d): %s", verify_resp.status_code, verify_resp.text)
        return False

    # Ensure KV-v2 secret engine is enabled
    root_token = saved_keys.get("root_token") or dev_token
    mount_point = settings.OPENBAO_MOUNT_POINT.strip("/")

    mounts_resp = client.get("/v1/sys/mounts", headers={"X-Vault-Token": root_token})
    if mounts_resp.status_code == 200:
        existing_mounts = mounts_resp.json().keys()
        if f"{mount_point}/" not in existing_mounts:
            logger.info("Mounting KV-v2 secrets engine at /%s...", mount_point)
            mount_resp = client.post(
                f"/v1/sys/mounts/{mount_point}",
                headers={"X-Vault-Token": root_token},
                json={"type": "kv", "options": {"version": "2"}},
            )
            if mount_resp.status_code not in (200, 204):
                logger.warning("Could not mount KV engine at %s: %s", mount_point, mount_resp.text)
    else:
        # If mounts query failed with root_token, try dev_token
        pass

    # Ensure application token `dev_token` exists and is valid
    test_token_resp = client.get(f"/v1/{mount_point}/data/_health_probe", headers={"X-Vault-Token": dev_token})
    if test_token_resp.status_code in (401, 403) and root_token != dev_token:
        logger.info("Provisioning application token '%s'...", dev_token)
        token_create_resp = client.post(
            "/v1/auth/token/create",
            headers={"X-Vault-Token": root_token},
            json={"id": dev_token, "policies": ["root"], "no_parent": True, "ttl": "87600h"},
        )
        if token_create_resp.status_code in (200, 204):
            logger.info("Application token '%s' successfully created.", dev_token)
        else:
            logger.warning("Failed creating application token: %s", token_create_resp.text)

    logger.info("OpenBao is fully initialized, unsealed, and verified.")
    return True


if __name__ == "__main__":
    success = ensure_openbao_ready()
    sys.exit(0 if success else 1)
