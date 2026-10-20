"""Authentication, password hashing, and JWT security utilities."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt

from app.core.config import settings

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt salt."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        pwd_bytes = plain_password.encode("utf-8")
        hash_bytes = hashed_password.encode("utf-8")
        return bcrypt.checkpw(pwd_bytes, hash_bytes)
    except Exception as exc:
        logger.warning("Error verifying password hash: %s", exc)
        return False


def validate_password_complexity(password: str) -> tuple[bool, str]:
    """Validate password according to PASSWORD_COMPLEXITY_REGEX.

    Returns (is_valid, error_message).
    If regex is unset or empty, any non-empty string is valid.
    """
    if not password:
        return False, "密码不能为空"

    regex = getattr(settings, "PASSWORD_COMPLEXITY_REGEX", None)
    if not regex:
        # No complexity or length restrictions
        return True, ""

    try:
        pattern = re.compile(regex)
        if pattern.search(password):
            return True, ""
        rule_desc = getattr(settings, "PASSWORD_RULE_DESCRIPTION", "密码不符合复杂度规则")
        return False, rule_desc
    except re.error as err:
        logger.error("Invalid PASSWORD_COMPLEXITY_REGEX: %s", err)
        return True, ""


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """Create an RFC 7519 compliant JSON Web Token (JWT)."""
    to_encode = data.copy()
    if expires_delta is not None:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire_minutes = getattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", None) or 120
        expire = datetime.now(UTC) + timedelta(minutes=expire_minutes)

    to_encode.update({"exp": expire, "iat": datetime.now(UTC)})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except jwt.PyJWTError as exc:
        logger.debug("Failed decoding JWT token: %s", exc)
        return None
