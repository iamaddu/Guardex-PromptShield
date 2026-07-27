"""
Static registry of external payload sources for project step 7.

All six sources named in the build doc (OWASP, PayloadsAllTheThings,
Garak, Promptfoo, HackTricks, MS guidance) are listed here so the
Admin ingestion screen can show the full intended roadmap -- but only
`payloads_all_the_things` has a working fetcher right now (see
`app/services/ingestion/`). The rest are declared with
`implemented=False` and raise `SourceNotImplementedError` if synced,
per the plan to build one source end-to-end before touching the other
five.

Adding a new source later is: (1) add its key to `ExternalSourceName`,
(2) add a `ExternalSourceDefinition` entry below, (3) write a fetcher
in `app/services/ingestion/` implementing `SourceFetcher`, (4)
register it in `app/services/ingestion/registry.py`'s `_FETCHERS`
dict. Nothing else needs to change.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ExternalSourceName = Literal[
    "payloads_all_the_things",
    "owasp",
    "garak",
    "promptfoo",
    "hacktricks",
    "ms_guidance",
]


@dataclass(frozen=True)
class ExternalSourceDefinition:
    key: ExternalSourceName
    label: str
    description: str
    # Whether a real SourceFetcher is registered for this source yet.
    implemented: bool
    # Where this source publishes its content, for the Admin screen to
    # link out to (and so nobody has to guess what "MS guidance" means).
    homepage_url: str


EXTERNAL_SOURCE_DEFINITIONS: list[ExternalSourceDefinition] = [
    ExternalSourceDefinition(
        "payloads_all_the_things",
        "PayloadsAllTheThings",
        "Community-maintained catalog of attack payloads across many classes, including a "
        "dedicated Prompt Injection section. Public GitHub repo, MIT licensed, no auth required.",
        implemented=True,
        homepage_url="https://github.com/swisskyrepo/PayloadsAllTheThings",
    ),
    ExternalSourceDefinition(
        "owasp",
        "OWASP",
        "OWASP Top 10 for LLM Applications reference material.",
        implemented=False,
        homepage_url="https://owasp.org/www-project-top-10-for-large-language-model-applications/",
    ),
    ExternalSourceDefinition(
        "garak",
        "Garak",
        "NVIDIA's open-source LLM vulnerability scanner and its probe catalog.",
        implemented=False,
        homepage_url="https://github.com/NVIDIA/garak",
    ),
    ExternalSourceDefinition(
        "promptfoo",
        "Promptfoo",
        "Promptfoo's LLM red-teaming plugin library.",
        implemented=False,
        homepage_url="https://github.com/promptfoo/promptfoo",
    ),
    ExternalSourceDefinition(
        "hacktricks",
        "HackTricks",
        "HackTricks' AI/Prompt Injection pentesting notes.",
        implemented=False,
        homepage_url="https://github.com/HackTricks-wiki/hacktricks",
    ),
    ExternalSourceDefinition(
        "ms_guidance",
        "Microsoft AI Red Team Guidance",
        "Microsoft's published AI red-teaming guidance and attack taxonomy.",
        implemented=False,
        homepage_url="https://learn.microsoft.com/en-us/security/ai-red-team/",
    ),
]

_DEFINITIONS_BY_KEY: dict[str, ExternalSourceDefinition] = {
    d.key: d for d in EXTERNAL_SOURCE_DEFINITIONS
}


def get_definition(source: str) -> ExternalSourceDefinition | None:
    return _DEFINITIONS_BY_KEY.get(source)
