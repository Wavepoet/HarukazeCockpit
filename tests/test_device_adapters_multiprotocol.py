"""Test suite for multi-protocol device adapters and gateway dispatch.

Covers RESTCONF, Vendor REST (eAPI / NX-API), NETCONF, Telnet, SNMP adapters,
and DeviceAdapterGateway protocol resolution.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import httpx

from app.adapters.base import (
    DeviceAdapterError,
    DeviceAuthError,
    DeviceConnectionError,
    ExecutionStatus,
)
from app.adapters.gateway import DeviceAdapterGateway
from app.adapters.netconf import NetconfAdapter
from app.adapters.restconf import RestconfAdapter
from app.adapters.snmp import SnmpAdapter
from app.adapters.telnet import TelnetAdapter
from app.adapters.vendor_rest import VendorRestAdapter
from app.models.device import DeviceAsset


# ---------------------------------------------------------------------------
# 1. RESTCONF Adapter Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_restconf_check_alive_success() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=101,
        name="edge-restconf-01",
        ip_address="192.168.10.1",
        port=443,
        category="switch",
        platform="cisco_iosxe",
        protocol="restconf",
        extra_metadata={"protocol_options": {"root_path": "/restconf", "tls_verify": False}},
    )
    adapter = gateway.create_adapter(device, credentials={"username": "admin", "password": "secret"})

    mock_resp = httpx.Response(200, json={"ietf-restconf:restconf": {}})

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        alive = await adapter.check_alive()
        assert alive is True
        mock_get.assert_called_once()
        args, _ = mock_get.call_args
        assert "/restconf" in args[0]


@pytest.mark.asyncio
async def test_restconf_execute_command_yang_json() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=102,
        name="core-restconf-02",
        ip_address="192.168.10.2",
        port=443,
        category="switch",
        platform="cisco_iosxe",
        protocol="restconf",
        extra_metadata={"protocol_options": {"tls_verify": False}},
    )
    adapter = gateway.create_adapter(device, credentials={"token": "bearer-token-123"})

    mock_resp = httpx.Response(
        200,
        text='{"ietf-interfaces:interfaces": {"interface": [{"name": "GigabitEthernet1"}]}}',
        headers={"content-type": "application/yang-data+json"},
    )

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        res = await adapter.execute_command("data/ietf-interfaces:interfaces")
        assert res.status == ExecutionStatus.SUCCESS
        assert "GigabitEthernet1" in res.stdout
        assert res.structured_data is not None


# ---------------------------------------------------------------------------
# 2. Vendor REST Adapter Tests (Arista eAPI / Cisco NX-API)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_vendor_rest_arista_eapi_check_alive_and_exec() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=201,
        name="leaf-arista-01",
        ip_address="10.0.0.1",
        port=443,
        category="switch",
        platform="arista_eos",
        protocol="vendor_api",
        extra_metadata={"protocol_options": {"vendor_type": "arista_eapi", "use_ssl": True, "tls_verify": False}},
    )
    adapter = gateway.create_adapter(device, credentials={"username": "admin", "password": "pwd"})

    mock_resp = httpx.Response(
        200,
        json={
            "jsonrpc": "2.0",
            "result": [{"version": "4.28.1F", "modelName": "DCS-7050SX-64"}],
            "id": "cockpit-probe",
        },
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_resp
        alive = await adapter.check_alive()
        assert alive is True

        res = await adapter.execute_command("show version")
        assert res.status == ExecutionStatus.SUCCESS
        assert "DCS-7050SX-64" in res.stdout


@pytest.mark.asyncio
async def test_vendor_rest_cisco_nxapi_auth_error() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=202,
        name="nexus-cisco-01",
        ip_address="10.0.0.2",
        port=443,
        category="switch",
        platform="cisco_nxos",
        protocol="vendor_api",
        extra_metadata={"protocol_options": {"vendor_type": "cisco_nxapi"}},
    )
    adapter = gateway.create_adapter(device, credentials={"username": "baduser", "password": "bad"})

    mock_resp = httpx.Response(401, json={"error": "Unauthorized"})

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_resp
        with pytest.raises(DeviceAuthError):
            await adapter.check_alive()

        res = await adapter.execute_command("show version")
        assert res.status == ExecutionStatus.FAILED
        assert "401" in res.stderr


# ---------------------------------------------------------------------------
# 3. NETCONF Adapter Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_netconf_probe_socket() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=301,
        name="netconf-router-01",
        ip_address="192.168.1.1",
        port=830,
        category="switch",
        platform="cisco_iosxe",
        protocol="netconf",
        extra_metadata={"protocol_options": {"transport": "ssh"}},
    )
    adapter = gateway.create_adapter(device, credentials={"username": "admin", "password": "pwd"})

    mock_conn = MagicMock()
    mock_chan = MagicMock()
    mock_reader = AsyncMock()
    mock_reader.read = AsyncMock(
        return_value=b'<hello xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">'
        b'<capabilities><capability>urn:ietf:params:netconf:base:1.0</capability></capabilities>'
        b'<session-id>42</session-id></hello>]]>]]>'
    )
    mock_writer = MagicMock()
    mock_writer.write = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.close = MagicMock()
    mock_writer.wait_closed = AsyncMock()
    mock_conn.open_session = AsyncMock(return_value=(mock_chan, mock_reader, mock_writer))
    mock_conn.close = MagicMock()
    mock_conn.wait_closed = AsyncMock()

    with patch("asyncssh.connect", new_callable=AsyncMock) as mock_ssh_connect:
        mock_ssh_connect.return_value = mock_conn

        alive = await adapter.check_alive()
        assert alive is True
        mock_ssh_connect.assert_called_once()


# ---------------------------------------------------------------------------
# 4. Telnet Adapter Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_telnet_probe_and_execute() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=401,
        name="legacy-telnet-sw",
        ip_address="192.168.20.1",
        port=23,
        category="switch",
        platform="cisco_ios",
        protocol="telnet",
        extra_metadata={"protocol_options": {"telnet_encoding": "utf-8"}},
    )
    adapter = gateway.create_adapter(device, credentials={"username": "admin", "password": "cisco"})

    with patch("asyncio.open_connection", new_callable=AsyncMock) as mock_open:
        mock_reader = AsyncMock()
        # Simulate initial banner and command execution
        mock_reader.read = AsyncMock(side_effect=[
            b"User Access Verification\r\nUsername: ",
            b"Password: ",
            b"Switch# ",
            b"show version\r\nCisco IOS Software, C2960 Software\r\nSwitch# ",
            b"",
        ])
        mock_writer = MagicMock()
        mock_writer.write = MagicMock()
        mock_writer.drain = AsyncMock()
        mock_writer.close = MagicMock()
        mock_writer.wait_closed = AsyncMock()
        mock_open.return_value = (mock_reader, mock_writer)

        res = await adapter.execute_command("show version")
        assert res.status == ExecutionStatus.SUCCESS
        assert "C2960" in res.stdout


# ---------------------------------------------------------------------------
# 5. SNMP Adapter Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_snmp_check_alive_udp() -> None:
    gateway = DeviceAdapterGateway()
    device = DeviceAsset(
        id=501,
        name="snmp-switch-01",
        ip_address="192.168.30.1",
        port=161,
        category="switch",
        platform="cisco_ios",
        protocol="snmp",
        extra_metadata={"protocol_options": {"snmp_version": "v2c"}},
    )
    adapter = gateway.create_adapter(device, credentials={"community": "public"})

    with patch("asyncio.get_running_loop") as mock_get_loop:
        mock_loop = MagicMock()
        mock_loop.sock_sendto = AsyncMock(return_value=32)
        mock_loop.sock_recvfrom = AsyncMock(return_value=(b"\x30\x20response_oid", ("192.168.30.1", 161)))
        mock_get_loop.return_value = mock_loop

        alive = await adapter.check_alive()
        assert alive is True
        mock_loop.sock_sendto.assert_called_once()
        mock_loop.sock_recvfrom.assert_called_once()


# ---------------------------------------------------------------------------
# 6. DeviceAdapterGateway Protocol Resolution Tests
# ---------------------------------------------------------------------------


def test_gateway_resolves_all_protocols() -> None:
    gateway = DeviceAdapterGateway()

    dev_ssh = DeviceAsset(id=1, name="d1", ip_address="1.1.1.1", port=22, platform="linux", protocol="ssh")
    dev_restconf = DeviceAsset(id=2, name="d2", ip_address="1.1.1.2", port=443, platform="cisco_iosxe", protocol="restconf")
    dev_vendor = DeviceAsset(id=3, name="d3", ip_address="1.1.1.3", port=443, platform="arista_eos", protocol="vendor_api")
    dev_netconf = DeviceAsset(id=4, name="d4", ip_address="1.1.1.4", port=830, platform="cisco_iosxe", protocol="netconf")
    dev_telnet = DeviceAsset(id=5, name="d5", ip_address="1.1.1.5", port=23, platform="cisco_ios", protocol="telnet")
    dev_snmp = DeviceAsset(id=6, name="d6", ip_address="1.1.1.6", port=161, platform="cisco_ios", protocol="snmp")

    assert type(gateway.create_adapter(dev_ssh)).__name__ == "LinuxSSHAdapter"
    assert isinstance(gateway.create_adapter(dev_restconf), RestconfAdapter)
    assert isinstance(gateway.create_adapter(dev_vendor), VendorRestAdapter)
    assert isinstance(gateway.create_adapter(dev_netconf), NetconfAdapter)
    assert isinstance(gateway.create_adapter(dev_telnet), TelnetAdapter)
    assert isinstance(gateway.create_adapter(dev_snmp), SnmpAdapter)
