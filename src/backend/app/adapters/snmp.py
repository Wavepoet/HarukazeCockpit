"""SNMP device adapter: Lightweight asynchronous UDP SNMP probe engine."""

from __future__ import annotations

import asyncio
import logging
import random
import socket
import struct
import time
from typing import Any

from app.adapters.base import (
    BaseDeviceAdapter,
    DeviceConnectionError,
    DeviceTimeoutError,
    ExecutionResult,
    ExecutionStatus,
)

logger = logging.getLogger(__name__)

# Standard ASN.1 BER OID for sysDescr.0: 1.3.6.1.2.1.1.1.0
SYS_DESCR_OID = b"\x2b\x06\x01\x02\x01\x01\x01\x00"


def _build_snmp_v2c_get(community: str, req_id: int) -> bytes:
    """Construct an RFC 1905 SNMPv2c GetRequest packet for sysDescr.0."""
    comm_bytes = community.encode("latin1", errors="replace")
    req_id_bytes = struct.pack(">I", req_id)

    # VarBind: OID + NULL
    varbind_val = b"\x06\x08" + SYS_DESCR_OID + b"\x05\x00"
    varbind = b"\x30" + bytes([len(varbind_val)]) + varbind_val
    varbind_list = b"\x30" + bytes([len(varbind)]) + varbind

    # GetRequest PDU: tag 0xa0
    pdu_body = (
        b"\x02\x04" + req_id_bytes + b"\x02\x01\x00\x02\x01\x00" + varbind_list
    )
    pdu = b"\xa0" + bytes([len(pdu_body)]) + pdu_body

    # SNMP message: version 1 (SNMPv2c) + community + PDU
    version_bytes = b"\x02\x01\x01"
    comm_field = b"\x04" + bytes([len(comm_bytes)]) + comm_bytes
    msg_body = version_bytes + comm_field + pdu

    return b"\x30" + bytes([len(msg_body)]) + msg_body


class SnmpAdapter(BaseDeviceAdapter):
    """Asynchronous SNMP adapter for non-intrusive UDP metric and alive checks."""

    def __init__(
        self,
        host: str,
        port: int = 161,
        username: str = "",
        password: str | None = None,
        private_key: str | None = None,
        timeout: float = 5.0,
        device_id: str | None = None,
        **kwargs: Any,
    ):
        super().__init__(
            host=host,
            port=port,
            username=username,
            password=password,
            private_key=private_key,
            timeout=timeout,
            device_id=device_id,
            **kwargs,
        )
        protocol_options = self.extra_params.get("protocol_options") or {}
        self.community = (
            self.extra_params.get("community")
            or protocol_options.get("community")
            or "public"
        )
        self.snmp_version = protocol_options.get("snmp_version", "2c")

    async def connect(self) -> None:
        """No persistent session required for connectionless UDP."""
        self._is_connected = True

    async def disconnect(self) -> None:
        """No teardown required for UDP."""
        self._is_connected = False

    async def check_alive(self) -> bool:
        """Send a UDP SNMPv2c GetRequest probe to verify device reachability."""
        req_id = random.randint(1000, 65535)
        packet = _build_snmp_v2c_get(self.community, req_id)

        loop = asyncio.get_running_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setblocking(False)

        try:
            await loop.sock_sendto(sock, packet, (self.host, self.port))
            # Wait for response within timeout
            data, _ = await asyncio.wait_for(
                loop.sock_recvfrom(sock, 2048),
                timeout=self.timeout,
            )
            # Valid SNMP response sequence received
            return len(data) > 0 and data[0] == 0x30
        except (TimeoutError, asyncio.TimeoutError) as exc:
            raise DeviceTimeoutError(f"SNMP probe timed out on {self.host}:{self.port}") from exc
        except Exception as exc:
            raise DeviceConnectionError(f"SNMP UDP probe failed to {self.host}:{self.port}: {exc}") from exc
        finally:
            sock.close()

    async def execute_command(self, cmd: str, timeout: float | None = None) -> ExecutionResult:
        """Perform SNMP query and return raw response string."""
        start_t = time.perf_counter()
        req_timeout = timeout or self.timeout
        try:
            is_up = await asyncio.wait_for(self.check_alive(), timeout=req_timeout)
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.SUCCESS if is_up else ExecutionStatus.FAILED,
                stdout=f"SNMP probe to {self.host}:{self.port} returned response ({self.community})",
                exit_code=0 if is_up else 1,
                duration_ms=duration_ms,
                extra={"protocol": "snmp", "community": self.community},
            )
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_t) * 1000, 2)
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                stdout="",
                stderr=str(exc),
                exit_code=1,
                duration_ms=duration_ms,
            )
