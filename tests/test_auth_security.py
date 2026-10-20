"""Unit tests for password hashing, regex validation, and JWT tokens."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
import pytest

from app.core.auth_security import (
    create_access_token,
    decode_access_token,
    hash_password,
    validate_password_complexity,
    verify_password,
)
from app.core.config import settings


def test_password_hashing_and_verification() -> None:
    raw_pass = "TestPassword@123"
    hashed = hash_password(raw_pass)
    assert hashed != raw_pass
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$")
    assert verify_password(raw_pass, hashed) is True
    assert verify_password("WrongPassword@123", hashed) is False


def test_password_complexity_default_rule() -> None:
    # Valid: 6+ chars, upper, lower, digit, special symbol
    valid, msg = validate_password_complexity("Abc12#")
    assert valid is True
    assert msg == ""

    # Invalid: missing digit
    valid, msg = validate_password_complexity("Abcdef#")
    assert valid is False
    assert "密码必须至少包含" in msg

    # Invalid: missing uppercase
    valid, msg = validate_password_complexity("abc123#")
    assert valid is False

    # Invalid: missing special symbol
    valid, msg = validate_password_complexity("Abc12345")
    assert valid is False

    # Invalid: less than 6 chars
    valid, msg = validate_password_complexity("Ab1#")
    assert valid is False


def test_password_complexity_disabled_rule() -> None:
    with patch.object(settings, "PASSWORD_COMPLEXITY_REGEX", None):
        # When regex is None or empty, even short passwords pass
        valid, msg = validate_password_complexity("123")
        assert valid is True

    with patch.object(settings, "PASSWORD_COMPLEXITY_REGEX", ""):
        valid, msg = validate_password_complexity("a")
        assert valid is True


def test_jwt_create_and_decode_default_expiration() -> None:
    payload = {"sub": "123", "username": "admin", "role": "admin"}
    token = create_access_token(payload)
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "123"
    assert decoded["username"] == "admin"
    assert decoded["role"] == "admin"

    # Default expiration should be ~120 minutes
    exp = datetime.fromtimestamp(decoded["exp"], UTC)
    iat = datetime.fromtimestamp(decoded["iat"], UTC)
    diff_minutes = (exp - iat).total_seconds() / 60
    assert 119 <= diff_minutes <= 121


def test_jwt_expired_token_handling() -> None:
    payload = {"sub": "123", "username": "admin"}
    # Token that expired 10 minutes ago
    token = create_access_token(payload, expires_delta=timedelta(minutes=-10))
    decoded = decode_access_token(token)
    assert decoded is None
