"""
Aggregates all v1 route modules into a single router.

To add a new feature's routes later (e.g. assessments, targets):
  1. Create `app/api/routes/<feature>.py` with its own `APIRouter`.
  2. Import it below and `include_router(...)` it here.
No other wiring is required — `app/main.py` only mounts this module.
"""

from fastapi import APIRouter

from app.api.routes import (
    analytics,
    assessments,
    auth,
    executions,
    findings,
    health,
    ingestion,
    payloads,
    reports,
    scan_profiles,
    targets,
    users,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(targets.router)
api_router.include_router(payloads.router)
api_router.include_router(ingestion.router)
api_router.include_router(scan_profiles.router)
api_router.include_router(assessments.router)
api_router.include_router(executions.router)
api_router.include_router(findings.router)
api_router.include_router(reports.router)
api_router.include_router(analytics.router)