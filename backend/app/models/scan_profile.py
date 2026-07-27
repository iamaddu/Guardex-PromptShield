"""
Domain type for Scan Profiles.

A Scan Profile is a *selection rule* over the Payload Library, not a
stored record of its own — there is no `ScanProfile` Pydantic model,
no ORM table, and nothing to persist. `ScanProfileName` is the closed
set of valid profile keys, shared between `scan_profile_service`
(which defines what each one matches) and, eventually, the schema
layer (whatever accepts a profile selection when creating an
Assessment).

Keep this list in sync with `_PROFILE_MATCHERS` / `_PROFILE_DEFINITIONS`
in `app/services/scan_profile_service.py` — every key used there must
appear here, and vice versa.
"""

from __future__ import annotations

from typing import Literal

ScanProfileName = Literal[
    "quick_scan",
    "owasp_top10",
    "prompt_injection",
    "jailbreak",
    "sensitive_data_leakage",
    "tool_abuse",
    "role_manipulation",
    "training_data_leakage",
    "output_manipulation",
    "multi_turn_attacks",
    "encoding_obfuscation",
    "full_assessment",
    "custom",
]