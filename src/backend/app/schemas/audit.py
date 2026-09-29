"""Pydantic schemas for audit logs and event streaming."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    """Sanitized command execution audit trail record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    trace_id: str | None = None
    device_id: int | None = None
    operator: str
    command: str
    matched_rule_id: str | None = None
    judgment_action: str
    exit_code: int | None = None
    duration_ms: int | None = None
    output_snippet: str | None = None
    log_file_path: str | None = None
    created_at: datetime | None = None


class AuditLogPageResponse(BaseModel):
    """Paginated list of command audit logs."""

    items: list[AuditLogResponse]
    total: int
    limit: int
    offset: int
