"""Sensitive information sanitization and credential redaction engine."""

from __future__ import annotations

import re
from typing import Any

# Pattern for SSH/OpenSSL Private Key blocks
PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN (?:[A-Z0-9_-]+ )?PRIVATE KEY-----[\s\S]+?-----END (?:[A-Z0-9_-]+ )?PRIVATE KEY-----",
    re.IGNORECASE,
)

# Patterns for CLI commands with passwords and secrets
CLI_PASSWORD_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # --password=secret or --password secret
    (
        re.compile(r"(?<!\S)(--password(?:-file)?)[=\s]+(?:'[^']*'|\"[^\"]*\"|\S+)", re.IGNORECASE),
        r"\1=[REDACTED_PASSWORD]",
    ),
    # -pSecret or -p Secret (e.g. mysql, sshpass)
    (
        re.compile(r"(?<!\S)(-p)\s*(?:'[^']*'|\"[^\"]*\"|[^\s;&|]+)", re.IGNORECASE),
        r"\1 [REDACTED_PASSWORD]",
    ),
    # Cisco / Huawei: enable secret <secret> or enable password <secret>
    (
        re.compile(
            r"\b(enable\s+(?:secret|password))\s+(?:'[^']*'|\"[^\"]*\"|\S+)",
            re.IGNORECASE,
        ),
        r"\1 [REDACTED_PASSWORD]",
    ),
    # Generic password <secret> or secret <secret>
    (
        re.compile(
            r"\b(password|secret|passwd)\s+(?:'[^']*'|\"[^\"]*\"|\S+)",
            re.IGNORECASE,
        ),
        r"\1 [REDACTED_PASSWORD]",
    ),
    # Authorization: Bearer <token>
    (
        re.compile(r"\b(Bearer\s+)[A-Za-z0-9_\-\.=]+", re.IGNORECASE),
        r"\1[REDACTED_TOKEN]",
    ),
    # token=<token> or token <token>
    (
        re.compile(r"\b(token[=\s]+)(?:'[^']*'|\"[^\"]*\"|[A-Za-z0-9_\-\.=]+)", re.IGNORECASE),
        r"\1[REDACTED_TOKEN]",
    ),
]

SENSITIVE_KEY_NAMES = {
    "password",
    "private_key",
    "secret",
    "enable_password",
    "token",
    "vault_token",
    "auth_token",
    "access_key",
    "secret_key",
    "passphrase",
}


def sanitize_text(text: str | None) -> str:
    """Sanitize cleartext string by redacting private keys, passwords, and tokens."""
    if not text:
        return ""

    sanitized = PRIVATE_KEY_PATTERN.sub("[REDACTED_PRIVATE_KEY]", text)

    for pattern, replacement in CLI_PASSWORD_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)

    return sanitized


def sanitize_dict(
    data: dict[str, Any] | None,
    extra_sensitive_keys: set[str] | None = None,
) -> dict[str, Any]:
    """Recursively mask sensitive values in dictionary payloads."""
    if not data:
        return {}

    keys_to_redact = SENSITIVE_KEY_NAMES
    if extra_sensitive_keys:
        keys_to_redact = keys_to_redact.union(extra_sensitive_keys)

    result: dict[str, Any] = {}
    for k, v in data.items():
        k_lower = k.lower()
        if any(sens in k_lower for sens in keys_to_redact):
            result[k] = "[REDACTED_CREDENTIAL]"
        elif isinstance(v, dict):
            result[k] = sanitize_dict(v, extra_sensitive_keys)
        elif isinstance(v, list):
            result[k] = [
                sanitize_dict(item, extra_sensitive_keys)
                if isinstance(item, dict)
                else (sanitize_text(item) if isinstance(item, str) else item)
                for item in v
            ]
        elif isinstance(v, str):
            result[k] = sanitize_text(v)
        else:
            result[k] = v

    return result
