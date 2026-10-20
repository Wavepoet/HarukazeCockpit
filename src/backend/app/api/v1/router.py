"""API v1 router aggregator."""

from fastapi import APIRouter, Depends

from app.api.v1 import (
    agent,
    approvals,
    audit_logs,
    auth,
    chat_sessions,
    collectors,
    devices,
    health,
    pty,
    rules,
    runs,
    users,
)

from app.api.deps import get_current_active_user

api_router = APIRouter()

# Public unauthenticated routes
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router)

# Authenticated business routes (accessible by both admin and operator)
auth_dep = [Depends(get_current_active_user)]
api_router.include_router(users.router)  # Has internal role guards for admin-only endpoints
api_router.include_router(devices.router, dependencies=auth_dep)
api_router.include_router(collectors.router, dependencies=auth_dep)
api_router.include_router(audit_logs.router, dependencies=auth_dep)
api_router.include_router(runs.router, dependencies=auth_dep)
api_router.include_router(approvals.router, dependencies=auth_dep)
api_router.include_router(rules.router, dependencies=auth_dep)
api_router.include_router(pty.router, dependencies=auth_dep)
api_router.include_router(agent.router, dependencies=auth_dep)
api_router.include_router(chat_sessions.router, dependencies=auth_dep)


