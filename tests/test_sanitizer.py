"""Unit tests for sensitive data sanitizer."""

from app.core.sanitizer import sanitize_dict, sanitize_text


def test_sanitize_private_key():
    rsa_key = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0Y3J1k...\n"
        "-----END RSA PRIVATE KEY-----"
    )
    text = f"Connecting using key:\n{rsa_key}\nDone."
    sanitized = sanitize_text(text)
    assert "[REDACTED_PRIVATE_KEY]" in sanitized
    assert "MIIEowIBAAKCAQEA0Y3J1k" not in sanitized


def test_sanitize_cli_passwords():
    # Test --password argument
    cmd1 = "mysql -h 127.0.0.1 -u root --password=SuperSecretPassword db"
    assert sanitize_text(cmd1) == "mysql -h 127.0.0.1 -u root --password=[REDACTED_PASSWORD] db"

    # Test -p argument
    cmd2 = "sshpass -p MyP@ssw0rd ssh root@10.0.0.1"
    assert sanitize_text(cmd2) == "sshpass -p [REDACTED_PASSWORD] ssh root@10.0.0.1"

    # Test Cisco enable secret
    cmd3 = "enable secret Cisco12345"
    assert sanitize_text(cmd3) == "enable secret [REDACTED_PASSWORD]"

    # Test Bearer token
    cmd4 = "curl -H 'Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9' http://api"
    assert sanitize_text(cmd4) == "curl -H 'Authorization: Bearer [REDACTED_TOKEN]' http://api"


def test_sanitize_dict():
    payload = {
        "name": "switch-01",
        "ip_address": "192.168.1.1",
        "username": "admin",
        "password": "SecretPassword123",
        "private_key": "-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n-----END OPENSSH PRIVATE KEY-----",
        "nested": {
            "enable_password": "EnableSecret!",
            "command": "mysql -p 123456",
        },
    }
    sanitized = sanitize_dict(payload)
    assert sanitized["name"] == "switch-01"
    assert sanitized["ip_address"] == "192.168.1.1"
    assert sanitized["password"] == "[REDACTED_CREDENTIAL]"
    assert sanitized["private_key"] == "[REDACTED_CREDENTIAL]"
    assert sanitized["nested"]["enable_password"] == "[REDACTED_CREDENTIAL]"
    assert sanitized["nested"]["command"] == "mysql -p [REDACTED_PASSWORD]"
