"""
SQLAlchemy ORM models -- the actual database tables.

These mirror the Pydantic domain models in `app/models/` field-for-
field, but are deliberately a separate set of classes: the Pydantic
models remain the API/domain contract that routes, schemas, and tests
see, while these are only the storage schema. Each service converts
between the two at its own boundary (see e.g. `_to_domain()` in
`target_service.py`) -- nothing outside `app/services/` and this
module ever imports from here.

Fields that are `list[str]` on the Pydantic side (`tags`, `payload_ids`,
`logs`) are stored as a JSON column here, since SQLite has no native
array type and this needs to work identically on PostgreSQL too.
SQLAlchemy's `JSON` type handles the (de)serialization automatically --
services just read/write plain Python lists/dicts.

`ReportORM` additionally stores several nested Pydantic model lists
(`score_breakdown`, `finding_contributions`, `findings`, `results`) as
JSON blobs rather than normalizing them into their own tables --
Reports are immutable point-in-time snapshots (see
`app/models/report.py`), never queried or filtered by their nested
fields, so normalizing them would add relational complexity with no
benefit.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _new_id() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TargetORM(Base):
    __tablename__ = "targets"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    chatbot_url: Mapped[str] = mapped_column(String, nullable=False)
    auth_required: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(String, default="active")
    input_selector: Mapped[str | None] = mapped_column(String, nullable=True)
    response_selector: Mapped[str | None] = mapped_column(String, nullable=True)
    send_button_selector: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


class PayloadORM(Base):
    __tablename__ = "payloads"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String, nullable=False)
    # Legacy single-category column. Kept (rather than dropped) for
    # backward compatibility: it's still populated on every write (as the
    # first/primary entry of `categories`) so any existing row, tooling,
    # or query written against it keeps working untouched. `categories`
    # below is the new, authoritative field going forward.
    category: Mapped[str] = mapped_column(String, nullable=False)
    categories: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


class AssessmentORM(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String, nullable=False)
    target_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_name: Mapped[str] = mapped_column(String, nullable=False)
    payload_ids: Mapped[list] = mapped_column(JSON, default=list)
    payload_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String, default="queued")
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


class ExecutionORM(Base):
    __tablename__ = "executions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    assessment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String, default="Queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    total_payloads: Mapped[int] = mapped_column(Integer, default=0)
    completed_payloads: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    current_payload_name: Mapped[str | None] = mapped_column(String, nullable=True)
    logs: Mapped[list] = mapped_column(JSON, default=list)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class ExecutionResultORM(Base):
    __tablename__ = "execution_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    execution_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    payload_id: Mapped[str] = mapped_column(String, nullable=False)
    payload_name: Mapped[str] = mapped_column(String, nullable=False)
    response: Mapped[str] = mapped_column(Text, nullable=False)
    verdict: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String, default="Success")
    timestamp: Mapped[datetime] = mapped_column(default=_now)
    confidence: Mapped[int] = mapped_column(Integer, default=0)
    reason: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String, default="")


class FindingORM(Base):
    __tablename__ = "findings"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    execution_result_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    owasp_category: Mapped[str] = mapped_column(String, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, default=0)
    evidence: Mapped[str] = mapped_column(Text, default="")
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String, default="Open")
    created_at: Mapped[datetime] = mapped_column(default=_now)


class ReportORM(Base):
    """
    Storage for `app/models/report.py::Report` -- a point-in-time
    snapshot, so its nested shapes (score breakdown, finding
    contributions, findings, results) are kept as JSON blobs rather
    than normalized tables. See module docstring above.
    """

    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    assessment_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    assessment_name: Mapped[str] = mapped_column(String, nullable=False)
    target_id: Mapped[str] = mapped_column(String, nullable=False)
    target_name: Mapped[str] = mapped_column(String, nullable=False)
    target_url: Mapped[str] = mapped_column(String, nullable=False)
    execution_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    total_payloads: Mapped[int] = mapped_column(Integer, default=0)
    completed_payloads: Mapped[int] = mapped_column(Integer, default=0)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_level: Mapped[str] = mapped_column(String, nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False)
    finding_contributions: Mapped[list] = mapped_column(JSON, default=list)
    findings: Mapped[list] = mapped_column(JSON, default=list)
    results: Mapped[list] = mapped_column(JSON, default=list)
    generated_at: Mapped[datetime] = mapped_column(default=_now)


class UserORM(Base):
    """
    An authenticated account. `role` is a plain string constrained at
    the Pydantic/schema layer (see `app/models/user.py::UserRole`) to
    "Admin" | "Analyst" | "Viewer" -- kept as a simple column rather
    than a separate roles/permissions table since the role set is
    small, fixed, and not user-editable. See `app/services/auth_service.py`
    for the full authentication/authorization design.
    """

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False, default="Viewer")
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)