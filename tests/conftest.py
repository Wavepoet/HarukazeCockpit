"""Global pytest fixtures and auto-mocking for auth in unit/integration tests."""

import pytest
from unittest.mock import AsyncMock

from app.api.deps import get_current_active_user, require_admin, get_current_user
from app.main import app
from app.models.user import User


@pytest.fixture(autouse=True)
def auto_mock_auth_for_legacy_tests(request):
    """Automatically mock authentication for tests that don't test auth specifically.
    
    If the test file is 'test_auth_and_user_api.py' or explicitly tests auth security,
    we do not override auth dependencies so real token validation is tested.
    """
    test_file = request.node.fspath.basename
    if test_file in ("test_auth_and_user_api.py", "test_auth_security.py"):
        yield
        return

    # Provide a default mock active admin user for general business API tests
    mock_admin_user = User(
        id=1,
        username="admin",
        hashed_password="mock_hashed_password",
        role="admin",
        is_active=True,
    )

    app.dependency_overrides[get_current_user] = lambda: mock_admin_user
    app.dependency_overrides[get_current_active_user] = lambda: mock_admin_user
    app.dependency_overrides[require_admin] = lambda: mock_admin_user

    try:
        yield
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(get_current_active_user, None)
        app.dependency_overrides.pop(require_admin, None)
