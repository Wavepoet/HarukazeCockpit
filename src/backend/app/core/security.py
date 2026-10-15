"""Cryptographic helpers for local credential encryption and self-healing backup."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings

logger = logging.getLogger(__name__)


def _derive_master_key() -> bytes:
    """Derive a 256-bit symmetric encryption key from configuration."""
    seed = (
        getattr(settings, "CREDENTIAL_SECRET_KEY", None)
        or settings.POSTGRES_PASSWORD
        or "hzrukaze_default_secret_key_dev"
    ).encode("utf-8")
    return hashlib.sha256(seed).digest()


def encrypt_credentials(data: dict[str, Any] | None) -> str | None:
    """Encrypt credentials dictionary with AES-256-GCM into a URL-safe base64 string."""
    if not data:
        return None
    try:
        key = _derive_master_key()
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        plaintext = json.dumps(data, ensure_ascii=False).encode("utf-8")
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)
        return base64.b64encode(nonce + ciphertext).decode("ascii")
    except Exception as exc:
        logger.error("Failed encrypting credential payload: %s", exc)
        return None


def decrypt_credentials(payload: str | None) -> dict[str, Any]:
    """Decrypt an AES-256-GCM encrypted base64 payload into credentials dictionary."""
    if not payload:
        return {}
    try:
        key = _derive_master_key()
        aesgcm = AESGCM(key)
        raw = base64.b64decode(payload.encode("ascii"))
        if len(raw) < 13:
            return {}
        nonce = raw[:12]
        ciphertext = raw[12:]
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
        return json.loads(plaintext.decode("utf-8"))
    except Exception as exc:
        logger.warning("Failed decrypting credential payload: %s", exc)
        return {}
