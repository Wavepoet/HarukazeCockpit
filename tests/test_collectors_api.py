"""Integration tests for collector templates REST API endpoints."""

import httpx
import pytest
from httpx import ASGITransport

from app.main import app


@pytest.mark.asyncio
async def test_list_and_get_collector_templates_api():
    """Verify GET /api/v1/collectors and GET /api/v1/collectors/{name}."""
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Verify OpenAPI schema contains collector endpoints
        openapi_res = await client.get("/api/v1/openapi.json")
        assert openapi_res.status_code == 200
        paths = openapi_res.json()["paths"]
        assert "/api/v1/collectors" in paths
        assert "/api/v1/collectors/{name}" in paths

        # 2. List templates
        list_res = await client.get("/api/v1/collectors")
        assert list_res.status_code == 200
        items = list_res.json()
        assert isinstance(items, list)
        assert len(items) >= 3

        names = [item["name"] for item in items]
        assert "cisco-default-inspection" in names
        assert "huawei-default-inspection" in names
        assert "linux-default-inspection" in names

        # 3. Get single existing template
        detail_res = await client.get("/api/v1/collectors/cisco-default-inspection")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["name"] == "cisco-default-inspection"
        assert detail["platform"] == "cisco_ios"
        assert len(detail["commands"]) == 3
        assert detail["commands"][0]["command"] == "show running-config"
        assert detail["commands"][0]["is_critical"] is True

        # 4. Get by stem fallback
        detail_stem_res = await client.get("/api/v1/collectors/linux-default")
        assert detail_stem_res.status_code == 200
        assert detail_stem_res.json()["name"] == "linux-default-inspection"

        # 5. Get non-existent template
        missing_res = await client.get("/api/v1/collectors/non-existent-template-xyz")
        assert missing_res.status_code == 404
        assert "not found" in missing_res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_dynamic_hot_reloading_integration():
    """Verify adding a YAML file to collectors/ is immediately reflected without restart."""
    from app.services.snapshot.template_manager import find_project_collectors_root

    collectors_dir = find_project_collectors_root()
    test_file = collectors_dir / "test-ephemeral-live.yaml"

    try:
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # 1. Assert before creation: does not exist
            before_res = await client.get("/api/v1/collectors/test-ephemeral-live")
            assert before_res.status_code == 404

            # 2. Write file to collectors/ (simulating operator creating a template file)
            test_file.write_text(
                """
name: test-ephemeral-live
platform: arista_eos
description: Hot reload test template
commands:
  - command: show version
    timeout_sec: 12
""",
                encoding="utf-8",
            )

            # 3. Assert immediate availability via GET /api/v1/collectors
            list_res = await client.get("/api/v1/collectors")
            assert list_res.status_code == 200
            names = [item["name"] for item in list_res.json()]
            assert "test-ephemeral-live" in names

            # 4. Assert detail endpoint
            detail_res = await client.get("/api/v1/collectors/test-ephemeral-live")
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert detail["name"] == "test-ephemeral-live"
            assert detail["platform"] == "arista_eos"
            assert len(detail["commands"]) == 1
            assert detail["commands"][0]["command"] == "show version"
            assert detail["commands"][0]["timeout_sec"] == 12.0

    finally:
        if test_file.exists():
            test_file.unlink()

        # 5. Assert after deletion: removed immediately
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            after_res = await client.get("/api/v1/collectors/test-ephemeral-live")
            assert after_res.status_code == 404

