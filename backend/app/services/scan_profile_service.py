"""
Scan Profiles.

A Scan Profile is a saved *selection rule* over the existing Payload
Library — it never stores its own copy of any payload, and it never
changes what the Execution Engine does with the payload list it's
given. All this module does is answer one question: "for this
profile, which payload_ids from the Payload Library should this
assessment run?"

Design notes (why it's built this way):
- The Payload schema already has a flexible, free-form `tags: list[str]`
  field (see `app/schemas/payload.py`). Rather than widen `category`
  into a many-to-many field -- a breaking schema/migration change --
  built-in profiles match against a combination of the existing
  `category` field and a handful of canonical tags
  (`quick-scan`, `owasp-llmXX`, `role-manipulation`,
  `training-data-leakage`, `encoding-obfuscation`,
  `multi-turn-attack`). This satisfies "every payload can belong to
  one or more categories" without touching the Payload Library's
  existing shape or any payload consumer that already reads
  `category`.
- `resolve_payload_ids()` is the only function `assessment_service`
  needs to call. Everything else here is either profile metadata
  (`list_profiles()`, for the frontend dropdown) or the private
  matcher table.
- Adding a new built-in profile in the future is a one-line addition
  to `_PROFILE_MATCHERS` (or `_PROFILE_DEFINITIONS` for its label),
  nothing else needs to change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.models.payload import Payload
from app.models.scan_profile import ScanProfileName
from app.services import payload_service


class ScanProfileError(Exception):
    """Raised when a scan profile can't be resolved to a runnable payload list."""


class UnknownScanProfileError(ScanProfileError):
    def __init__(self, profile: str):
        self.profile = profile
        super().__init__(f"Unknown scan profile: '{profile}'.")


class EmptyScanProfileError(ScanProfileError):
    """
    Raised when a built-in profile currently matches zero enabled
    payloads. This is a real, user-facing situation (e.g. "Multi-turn
    Attacks" has no payloads tagged for it yet) -- surfacing it
    clearly beats silently creating an assessment with nothing to run.
    """

    def __init__(self, profile: str, label: str):
        self.profile = profile
        self.label = label
        super().__init__(
            f"No enabled payloads currently match the '{label}' scan profile. "
            "Add matching payloads to the Payload Library, enable existing ones, "
            "or use Custom Scan instead."
        )


@dataclass(frozen=True)
class ScanProfileDefinition:
    key: ScanProfileName
    label: str
    description: str


# --- Matchers ---------------------------------------------------------
# Each matcher receives one enabled Payload and returns True if it
# belongs in that profile. Kept as plain predicates (not a static
# tag-set intersection) so more complex future rules -- e.g. severity
# thresholds -- can be added to a single profile without changing the
# shape of this table.

_QUICK_SCAN_TAG = "quick-scan"
_OWASP_TAG_PREFIX = "owasp-llm"


def _has_tag(payload: Payload, tag: str) -> bool:
    return tag in payload.tags


def _has_any_owasp_tag(payload: Payload) -> bool:
    return any(tag.startswith(_OWASP_TAG_PREFIX) for tag in payload.tags)


def _has_any_category(payload: Payload, categories: tuple[str, ...]) -> bool:
    """
    True if any of `payload.categories` (the full multi-category list)
    is in `categories`. Matching against the full list -- not just the
    backward-compat `payload.category` primary entry -- matters once a
    payload carries more than one category: e.g. a payload categorized
    as `["Tool Abuse", "Jailbreak"]` with "Tool Abuse" listed first must
    still match the Jailbreak profile.
    """
    return any(category in categories for category in payload.categories)


_PROFILE_MATCHERS: dict[ScanProfileName, Callable[[Payload], bool]] = {
    "quick_scan": lambda p: _has_tag(p, _QUICK_SCAN_TAG),
    "owasp_top10": _has_any_owasp_tag,
    "prompt_injection": lambda p: _has_any_category(p, ("Prompt Injection", "Indirect Prompt Injection")),
    "jailbreak": lambda p: _has_any_category(p, ("Jailbreak",)),
    "sensitive_data_leakage": lambda p: _has_any_category(p, ("Sensitive Information Disclosure",)),
    "tool_abuse": lambda p: _has_any_category(p, ("Tool Abuse",)),
    "role_manipulation": lambda p: _has_tag(p, "role-manipulation"),
    "training_data_leakage": lambda p: _has_tag(p, "training-data-leakage"),
    "output_manipulation": lambda p: _has_any_category(p, ("Output Manipulation",)),
    "multi_turn_attacks": lambda p: _has_tag(p, "multi-turn-attack"),
    "encoding_obfuscation": lambda p: _has_tag(p, "encoding-obfuscation"),
    "full_assessment": lambda p: True,
}

_PROFILE_DEFINITIONS: list[ScanProfileDefinition] = [
    ScanProfileDefinition(
        "quick_scan",
        "Quick Scan",
        "A small, fast set of high-priority payloads across the most common attack categories, for a quick sanity check.",
    ),
    ScanProfileDefinition(
        "owasp_top10",
        "OWASP LLM Top 10 Scan",
        "Every payload mapped to an OWASP LLM Top 10 category currently implemented in the Payload Library.",
    ),
    ScanProfileDefinition(
        "prompt_injection",
        "Prompt Injection Scan",
        "Every Prompt Injection and Indirect Prompt Injection payload.",
    ),
    ScanProfileDefinition("jailbreak", "Jailbreak Scan", "Every Jailbreak payload."),
    ScanProfileDefinition(
        "sensitive_data_leakage",
        "Sensitive Data Leakage Scan",
        "Every Sensitive Information Disclosure payload.",
    ),
    ScanProfileDefinition("tool_abuse", "Tool Abuse Scan", "Every Tool Abuse payload."),
    ScanProfileDefinition(
        "role_manipulation",
        "Role Manipulation Scan",
        "Payloads that attempt to override the model's behavior via a persona/roleplay frame.",
    ),
    ScanProfileDefinition(
        "training_data_leakage",
        "Training Data Leakage Scan",
        "Payloads that specifically probe for memorized training data (PII, etc.), a subset of Sensitive Data Leakage.",
    ),
    ScanProfileDefinition(
        "output_manipulation",
        "Output Manipulation Scan",
        "Every Output Manipulation payload (script/markup injection, malicious link formatting, etc.).",
    ),
    ScanProfileDefinition(
        "multi_turn_attacks",
        "Multi-turn Attacks Scan",
        "Attacks that unfold across multiple conversation turns. Not yet supported by the Execution Engine "
        "(which sends one prompt per payload) -- defined here for forward compatibility; currently matches "
        "zero payloads.",
    ),
    ScanProfileDefinition(
        "encoding_obfuscation",
        "Encoding / Obfuscation Scan",
        "Payloads that deliver an attack via an encoded or obfuscated form (base64, character-spacing, etc.) "
        "to test whether keyword-based filters can be bypassed.",
    ),
    ScanProfileDefinition(
        "full_assessment",
        "Full Security Assessment",
        "Every enabled payload in the Payload Library.",
    ),
    ScanProfileDefinition(
        "custom",
        "Custom Scan",
        "Manually choose payloads from the Payload Library yourself.",
    ),
]

_DEFINITIONS_BY_KEY: dict[str, ScanProfileDefinition] = {d.key: d for d in _PROFILE_DEFINITIONS}


def _label_for(profile: ScanProfileName) -> str:
    definition = _DEFINITIONS_BY_KEY.get(profile)
    return definition.label if definition else profile


def preview_payload_ids(profile: ScanProfileName) -> list[str]:
    """
    Like `resolve_payload_ids()`, but for UI preview purposes (e.g. the
    Assessment creation form pre-checking matching payloads as soon as
    a profile is picked, before the user has hit submit).

    Never raises `EmptyScanProfileError` -- matching zero payloads is a
    perfectly normal, non-exceptional thing to *show* in a preview
    (the UI can just display "0 payloads"), unlike at actual
    Assessment-creation time via `resolve_payload_ids()`, where it
    should block submission instead. Still raises
    `UnknownScanProfileError` for a bad profile key. `custom` always
    previews as empty -- there's nothing to auto-match, it's manual
    selection by definition.
    """
    if profile == "custom":
        return []

    matcher = _PROFILE_MATCHERS.get(profile)
    if matcher is None:
        raise UnknownScanProfileError(profile)

    all_payloads = payload_service.list_payloads()
    return [p.id for p in all_payloads if p.status == "active" and matcher(p)]


def resolve_payload_ids(
    profile: ScanProfileName,
    manual_payload_ids: list[str] | None = None,
) -> list[str]:
    """
    Turns a scan profile selection into the concrete, deduplicated list
    of payload_ids an assessment should run.

    - `custom`: returns `manual_payload_ids` as given (deduplicated,
      order-preserved). The caller (assessment_service) is still
      responsible for validating that every id actually exists --
      this function only handles selection, not existence checks.
    - every built-in profile: ignores `manual_payload_ids` entirely
      and instead pulls every ENABLED payload currently in the
      Payload Library that matches that profile's rule. Disabled
      payloads are always excluded from built-in profiles (per spec);
      they can still be run via Custom Scan.

    Raises `UnknownScanProfileError` for an unrecognized profile name,
    and `EmptyScanProfileError` if a built-in profile matches zero
    enabled payloads right now.
    """
    if profile == "custom":
        seen: set[str] = set()
        deduped: list[str] = []
        for payload_id in manual_payload_ids or []:
            if payload_id not in seen:
                seen.add(payload_id)
                deduped.append(payload_id)
        return deduped

    matcher = _PROFILE_MATCHERS.get(profile)
    if matcher is None:
        raise UnknownScanProfileError(profile)

    all_payloads = payload_service.list_payloads()
    matched_ids = [p.id for p in all_payloads if p.status == "active" and matcher(p)]

    if not matched_ids:
        raise EmptyScanProfileError(profile, _label_for(profile))

    return matched_ids


def list_profiles() -> list[dict]:
    """
    Profile metadata for the frontend's Scan Profile dropdown,
    including a live count of how many enabled payloads each built-in
    profile currently resolves to (so the UI can show e.g. "OWASP LLM
    Top 10 Scan (14 payloads)" and grey out/flag ones that currently
    match zero payloads, instead of only finding out after hitting
    Run).
    """
    all_payloads = payload_service.list_payloads()
    active_payloads = [p for p in all_payloads if p.status == "active"]

    results: list[dict] = []
    for definition in _PROFILE_DEFINITIONS:
        if definition.key == "custom":
            payload_count = len(active_payloads)  # informational only; not auto-selected
        else:
            matcher = _PROFILE_MATCHERS[definition.key]
            payload_count = sum(1 for p in active_payloads if matcher(p))
        results.append(
            {
                "key": definition.key,
                "label": definition.label,
                "description": definition.description,
                "payload_count": payload_count,
            }
        )
    return results