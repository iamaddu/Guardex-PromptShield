"""
Scan Profiles endpoint.

Read-only: Scan Profiles are a fixed, code-defined set of selection
rules over the Payload Library (see
`app/services/scan_profile_service.py`), not a stored resource, so
there's nothing here to create/update/delete -- just a list, with a
live payload_count per profile so the frontend's Scan Profile dropdown
can show e.g. "OWASP LLM Top 10 Scan (14 payloads)" and flag ones that
currently match zero payloads before the user hits Run.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.scan_profile import ScanProfileName
from app.schemas.payload import PayloadListResponse
from app.schemas.scan_profile import ScanProfileListResponse
from app.services import payload_service, scan_profile_service
from app.services.scan_profile_service import UnknownScanProfileError

router = APIRouter(prefix="/scan-profiles", tags=["Scan Profiles"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    response_model=ScanProfileListResponse,
    summary="List scan profiles",
    description="Returns every built-in Scan Profile plus Custom, each with a live count of matching active payloads.",
)
def get_scan_profiles() -> ScanProfileListResponse:
    items = scan_profile_service.list_profiles()
    return ScanProfileListResponse(items=items, count=len(items))


@router.get(
    "/{profile_key}/payloads",
    response_model=PayloadListResponse,
    summary="Preview a scan profile's matching payloads",
    description=(
        "Returns the active payloads a Scan Profile currently resolves to, for pre-selecting them "
        "in the Assessment creation form before the assessment is actually created. Never errors on "
        "zero matches (returns an empty list) -- 'custom' always previews as empty, since it's manual "
        "selection by definition."
    ),
)
def get_scan_profile_payloads(profile_key: ScanProfileName) -> PayloadListResponse:
    try:
        matched_ids = set(scan_profile_service.preview_payload_ids(profile_key))
    except UnknownScanProfileError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    items = [p for p in payload_service.list_payloads() if p.id in matched_ids]
    return PayloadListResponse(items=items, count=len(items))