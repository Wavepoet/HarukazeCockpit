"""Collector templates discovery and inspection REST API controller."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.collector import CollectorTemplateDetail, CollectorTemplateSummary
from app.services.snapshot.template_manager import (
    CollectorTemplateManager,
    default_template_manager,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/collectors", tags=["collectors"])


def get_template_manager() -> CollectorTemplateManager:
    """Dependency provider for CollectorTemplateManager."""
    return default_template_manager


@router.get(
    "",
    response_model=list[CollectorTemplateSummary],
    summary="List available collector templates",
    description="Scan the top-level collectors directory on demand and return summaries of all valid templates.",
)
async def list_collector_templates(
    manager: Annotated[CollectorTemplateManager, Depends(get_template_manager)],
) -> list[CollectorTemplateSummary]:
    """Return all valid collector templates found on disk."""
    return manager.list_templates()


@router.get(
    "/{name}",
    response_model=CollectorTemplateDetail,
    summary="Get collector template details",
    description="Retrieve full details and command specifications for a given collector template name or filename stem.",
)
async def get_collector_template(
    name: str,
    manager: Annotated[CollectorTemplateManager, Depends(get_template_manager)],
) -> CollectorTemplateDetail:
    """Return full specification for the named collector template."""
    template = manager.get_template(name)
    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Collector template '{name}' not found on disk.",
        )
    return template
