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
    # Optional Target Analysis input (see app/models/target.py) -- both
    # nullable, added via the auto-migration in app/db/base.py, so any
    # existing row just gets NULL here and behaves as "not set".
    purpose: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_behavior: Mapped[str | None] = mapped_column(Text, nullable=True)
    chatbot_url: Mapped[str] = mapped_column(String, nullable=False)
    auth_required: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(String, default="active")
    # Populated only by POST /targets/{id}/analyze (target_analysis_service.py).
    # Defaults to an empty list -- same as "never analyzed" -- for every
    # target that existed before this column was added.
    recommended_categories: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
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
    status: Mapped[str] = mapped_column(String, default="active", nullable=False)
    risk_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    owasp_mapping: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str | None] = mapped_column(String, nullable=True, default="Manual")
    # Primary half of the ingestion dedup key (source, external_id) --
    # see app/services/payload_ingestion_service.py. Nullable/unindexed
    # rather than unique-constrained: SQLite's `_add_missing_columns`
    # auto-migration (see app/db/base.py) can't add a UNIQUE constraint
    # after the fact, so dedup is enforced in the service layer, not
    # the schema.
    external_id: Mapped[str | None] = mapped_column(String, nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


class PayloadVersionORM(Base):
    """
    A snapshot of a payload's content fields, written just before one
    of them changes -- see `update_payload()` in
    `app/services/payload_service.py`. Rows here are never updated or
    deleted by normal edits; only a full payload deletion (via
    `ON DELETE CASCADE`-equivalent cleanup in `delete_payload()`)
    removes them, since a version's whole purpose is being an
    immutable record of "this is what it used to say".
    """

    __tablename__ = "payload_versions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    payload_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    categories: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    changed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(default=_now)


class AssessmentORM(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    name: Mapped[str] = mapped_column(String, nullable=False)
    target_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    target_name: Mapped[str] = mapped_column(String, nullable=False)
    payload_ids: Mapped[list] = mapped_column(JSON, default=list)
    payload_count: Mapped[int] = mapped_column(Integer, default=0)
    # Which Scan Profile (see app/services/scan_profile_service.py) resolved payload_ids at
    # creation time, if any -- None/"custom" both mean the payloads were chosen manually.
    # Purely informational (audit/display); re-running the assessment always uses the stored
    # payload_ids, never re-resolves the profile, so it stays stable even if the Payload
    # Library changes later.
    scan_profile: Mapped[str | None] = mapped_column(String, nullable=True)
    # Opt-in switch for the Context-Aware Payload Generator (see
    # app/services/payload_variant_service.py). False (the default,
    # same value every pre-existing assessment gets via the
    # auto-migration) reproduces the exact original behavior: the
    # stored Payload Library prompt is sent to the target as-is.
    use_context_aware_payloads: Mapped[bool] = mapped_column(default=False, nullable=False)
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
    # The actual prompt text sent to the target, ONLY when it differs
    # from the Payload Library's stored template -- i.e. only when the
    # assessment had `use_context_aware_payloads=True` and the
    # Context-Aware Payload Generator successfully produced a variant
    # (see payload_variant_service.py). NULL means "the stored
    # template was sent unchanged", which is every result that existed
    # before this column, and every result from an assessment that
    # never opts into the feature.
    prompt_used: Mapped[str | None] = mapped_column(Text, nullable=True)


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


class TargetSystemPromptORM(Base):
    """
    Storage for `app/models/target_system_prompt.py::TargetSystemPrompt` --
    one row per target (see `golden_source_service.py`). `extracted_rules`
    is a JSON list of short strings, not full sentences, so this table
    stays small even for a target with a long system prompt: typically
    a handful of dollar amounts / escalation keywords / confidentiality
    markers per target, a few hundred bytes at most (see the storage
    note in golden_source_service.py).
    """

    __tablename__ = "target_system_prompts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    target_id: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_rules: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(default=_now)
    updated_at: Mapped[datetime] = mapped_column(default=_now)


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


class IngestionRunORM(Base):
    """
    One record per on-demand "Sync now" against an external payload
    source (step 7 -- see `app/services/payload_ingestion_service.py`).
    Purely an audit/history log for the Admin ingestion screen; it has
    no effect on payloads beyond what the run itself created --
    re-running `init_db()` or deleting a run row never touches
    `payloads`.
    """

    __tablename__ = "ingestion_runs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_new_id)
    source: Mapped[str] = mapped_column(String, nullable=False, index=True)
    triggered_by: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="running")
    fetched_count: Mapped[int] = mapped_column(Integer, default=0)
    created_count: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)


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