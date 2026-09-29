"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1 import audit_logs, devices, health

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(devices.router)
api_router.include_router(audit_logs.router)
