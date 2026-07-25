"""
Aggregates all v1 route modules into a single router.

`health` and `auth` are mounted without protection (you can't require
a token to get a token). Every other router is mounted with
`dependencies=[Depends(get_current_user)]`, which applies that check
to every route inside it -- so protecting a whole feature is a
one-line addition here, not a change to every route file.
"""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.api.routes import analytics, assessments, auth, executions, findings, health, payloads, reports, targets

api_router = APIRouter()

# Public.
api_router.include_router(health.router)
api_router.include_router(auth.router)

# Protected -- valid bearer token required.
_auth_dep = [Depends(get_current_user)]
api_router.include_router(targets.router, dependencies=_auth_dep)
api_router.include_router(payloads.router, dependencies=_auth_dep)
api_router.include_router(assessments.router, dependencies=_auth_dep)
api_router.include_router(executions.router, dependencies=_auth_dep)
api_router.include_router(findings.router, dependencies=_auth_dep)
api_router.include_router(reports.router, dependencies=_auth_dep)
api_router.include_router(analytics.router, dependencies=_auth_dep)