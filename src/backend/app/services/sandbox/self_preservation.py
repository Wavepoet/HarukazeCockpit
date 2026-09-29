"""Self-preservation immunity filter (SelfTargetFilter) for Agent Sandbox."""

from __future__ import annotations

import ipaddress
import logging
import re
import socket
from collections.abc import Iterable

from app.services.sandbox.schemas import (
    SandboxExecutionRequest,
    SelfTargetViolationError,
)

logger = logging.getLogger(__name__)

# Basic regex pattern to locate IPv4 addresses in arbitrary text
IPV4_REGEX = re.compile(
    r"\b(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
    r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
)

# Hostnames considered local/loopback
LOCAL_HOSTNAMES = {"localhost", "localhost.localdomain", "127.0.0.1", "::1", "0.0.0.0"}


class SelfTargetFilter:
    """Platform self-preservation filter.

    Enforces the platform self-preservation invariant: AI agents must never target,
    probe, scan, or compromise the hosting machine, local loopback, physical interfaces,
    or internal Docker bridges.
    """

    def __init__(self, additional_protected_ips: Iterable[str] | None = None) -> None:
        self._protected_ips: set[str] = set(LOCAL_HOSTNAMES)
        self.refresh_host_ips()
        if additional_protected_ips:
            for ip in additional_protected_ips:
                self._protected_ips.add(ip.strip())

    @property
    def protected_ips(self) -> set[str]:
        """Return the current set of protected host identifiers/IPs."""
        return set(self._protected_ips)

    def refresh_host_ips(self) -> None:
        """Dynamically detect and register all IP addresses of the host machine."""
        detected: set[str] = {"127.0.0.1", "::1", "0.0.0.0", "localhost"}

        # 1. Resolve host by hostname
        try:
            hostname = socket.gethostname()
            detected.add(hostname.lower())
            _, _, ip_list = socket.gethostbyname_ex(hostname)
            for ip in ip_list:
                detected.add(ip)
        except (socket.gaierror, OSError) as exc:
            logger.warning("Could not resolve hostname via gethostbyname_ex: %s", exc)

        # 2. Resolve via getaddrinfo
        try:
            addr_info = socket.getaddrinfo(socket.gethostname(), None)
            for item in addr_info:
                ip_addr = item[4][0]
                # Strip scope id from IPv6 if present
                clean_ip = ip_addr.split("%")[0]
                detected.add(clean_ip)
        except (socket.gaierror, OSError) as exc:
            logger.debug("Could not resolve getaddrinfo: %s", exc)

        self._protected_ips.update(detected)
        logger.info("SelfTargetFilter initialized with %d protected targets", len(self._protected_ips))

    def is_protected_target(self, target: str) -> bool:
        """Check if a target IP, hostname, or address represents the host infrastructure.

        Args:
            target: An IP address string or hostname.

        Returns:
            True if the target is protected / points to host platform.
        """
        clean_target = target.strip().lower()
        if not clean_target:
            return False

        if clean_target in self._protected_ips:
            return True

        # Check standard IP address properties (loopback, link-local, unspecified)
        try:
            ip_obj = ipaddress.ip_address(clean_target)
            if ip_obj.is_loopback or ip_obj.is_unspecified or ip_obj.is_link_local:
                return True
        except ValueError:
            pass

        return False

    def scan_code_for_violations(self, code: str) -> list[str]:
        """Scan script code for explicit mentions of protected host IPs or localhost."""
        violations: list[str] = []

        # Check for explicit 'localhost'
        if re.search(r"\blocalhost\b", code, re.IGNORECASE):
            violations.append("localhost")

        # Check extracted IPv4 addresses
        for match in IPV4_REGEX.finditer(code):
            ip = match.group(0)
            if self.is_protected_target(ip):
                violations.append(ip)

        return list(dict.fromkeys(violations))

    def validate_request(self, request: SandboxExecutionRequest) -> None:
        """Enforce self-preservation invariant on the execution request.

        Args:
            request: The pending sandbox execution request.

        Raises:
            SelfTargetViolationError: If request references protected host infrastructure.
        """
        # 1. Check explicit target_ips list
        for target_ip in request.target_ips:
            if self.is_protected_target(target_ip):
                msg = (
                    f"Self-target violation detected: target IP '{target_ip}' "
                    "points to the platform host or internal network."
                )
                logger.error("SECURITY ALERT: %s", msg)
                raise SelfTargetViolationError(msg, details={"violating_target": target_ip})

        # 2. Check code content for host IP references
        code_violations = self.scan_code_for_violations(request.code)
        if code_violations:
            violators_str = ", ".join(code_violations)
            msg = (
                f"Self-target violation detected in script content: [{violators_str}] "
                "references platform host or internal network."
            )
            logger.error("SECURITY ALERT: %s", msg)
            raise SelfTargetViolationError(msg, details={"code_violations": code_violations})
