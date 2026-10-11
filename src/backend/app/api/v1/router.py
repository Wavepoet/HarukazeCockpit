"""API v1 router aggregator."""

from fastapi import APIRouter

from app.api.v1 import agent, approvals, audit_logs, chat_sessions, collectors, devices, health, pty, rules, runs

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(devices.router)
api_router.include_router(collectors.router)
api_router.include_router(audit_logs.router)
api_router.include_router(runs.router)
api_router.include_router(approvals.router)
api_router.include_router(rules.router)
api_router.include_router(pty.router)
api_router.include_router(agent.router)
api_router.include_router(chat_sessions.router)


