"""Structured facts and the briefing arbiter. This module does not call a model."""

from __future__ import annotations

import re
from typing import Any

from data.pipelines.rfp_intake.departments import DEPARTMENT_IDS
from data.pipelines.rfp_intake.phi import contains_phi

TRIGGER_PHI = "phi-detected"
TRIGGER_CLAUSE = "baa-dpa-mismatch"
TRIGGER_CAPACITY = "capacity-vs-population"

CLAIRE = "Claire Whitfield"
TOM = "Tom Callahan"

_BAA = re.compile(r"business associate agreement|\bbaa\b", re.I)
_DPA = re.compile(r"data processing agreement|\bdpa\b", re.I)
_UK_GDPR = re.compile(r"uk gdpr", re.I)
_REFUSAL = re.compile(r"\b(?:no|not|without|never|omit|refuses|refuse)\b", re.I)
_CAPACITY = re.compile(r"committed capacity\s*[:#]?\s*(\d{1,7})", re.I)

PHI_RULE = "Hard stop: block the content. The final document must not be generated."
CLAUSE_RULE = (
    "Force request_changes on compliance and any section with the wrong privacy "
    "instrument until it matches the client country."
)
CAPACITY_RULE = (
    "Reduce the covered population or add committed capacity, then revise revenue "
    "and clinical. Compliance must already be clear of patient information."
)


def _affirmed(text: str, phrase: re.Pattern[str]) -> bool:
    present = False
    refused = False
    for sentence in re.split(r"[.!?\n]", text or ""):
        if not phrase.search(sentence):
            continue
        if _REFUSAL.search(sentence):
            refused = True
        else:
            present = True
    return present and not refused


def _capacity(section: dict[str, Any]) -> int | None:
    claims = section.get("claims") or {}
    value = claims.get("committed_capacity")
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    match = _CAPACITY.search(str(section.get("draft_content") or ""))
    if match:
        return int(match.group(1))
    return None


def _population(context: dict[str, Any]) -> int | None:
    handoff = context.get("handoff") or {}
    resolved = handoff.get("resolved_covered_population")
    if isinstance(resolved, int) and not isinstance(resolved, bool):
        return resolved
    metadata = context.get("metadata") or {}
    stated = metadata.get("covered_population")
    if isinstance(stated, int) and not isinstance(stated, bool):
        return stated
    return None


def build_facts(context: dict[str, Any]) -> dict[str, Any]:
    """Booleans and integers only. Draft text is not part of the arbiter input."""
    handoff = context.get("handoff") or {}
    metadata = context.get("metadata") or {}
    sections: dict[str, Any] = {}
    for section in context.get("sections") or []:
        department_id = str(section.get("department_id") or "")
        if department_id not in DEPARTMENT_IDS:
            continue
        draft = str(section.get("draft_content") or "")
        evaluation = section.get("evaluation") or {}
        flagged = bool(
            section.get("contains_phi")
            or evaluation.get("contains_phi")
            or contains_phi(draft)
        )
        sections[department_id] = {
            "contains_phi": flagged,
            "has_baa": _affirmed(draft, _BAA),
            "has_dpa": _affirmed(draft, _DPA),
            "has_uk_gdpr": _affirmed(draft, _UK_GDPR),
            "committed_capacity": _capacity(section),
        }
    for department_id in DEPARTMENT_IDS:
        sections.setdefault(
            department_id,
            {
                "contains_phi": False,
                "has_baa": False,
                "has_dpa": False,
                "has_uk_gdpr": False,
                "committed_capacity": None,
            },
        )
    return {
        "client_country": str(metadata.get("client_country") or ""),
        "covered_population": _population(context),
        "phi_hold": str(handoff.get("part2_guard") or "") == "phi_review_required",
        "sections": sections,
    }


def _clause_blocks(facts: dict[str, Any]) -> list[str]:
    country = facts.get("client_country")
    sections = facts.get("sections") or {}
    blocked: list[str] = []
    for department_id in DEPARTMENT_IDS:
        flags = sections.get(department_id) or {}
        if country == "US" and flags.get("has_dpa"):
            blocked.append(department_id)
        if country == "UK" and flags.get("has_baa"):
            blocked.append(department_id)
    compliance = sections.get("compliance") or {}
    if country == "US" and not compliance.get("has_baa"):
        if "compliance" not in blocked:
            blocked.append("compliance")
    if country == "UK" and not (compliance.get("has_dpa") and compliance.get("has_uk_gdpr")):
        if "compliance" not in blocked:
            blocked.append("compliance")
    return blocked


def _phi_blocks(facts: dict[str, Any]) -> list[str]:
    sections = facts.get("sections") or {}
    if facts.get("phi_hold"):
        return list(DEPARTMENT_IDS)
    return [
        department_id
        for department_id in DEPARTMENT_IDS
        if (sections.get(department_id) or {}).get("contains_phi")
    ]


def _capacity_gap(facts: dict[str, Any]) -> bool:
    population = facts.get("covered_population")
    clinical = (facts.get("sections") or {}).get("clinical") or {}
    capacity = clinical.get("committed_capacity")
    if not isinstance(population, int) or not isinstance(capacity, int):
        return False
    return capacity < population


def resolve_triggers(facts: dict[str, Any]) -> list[dict[str, Any]]:
    """Apply the briefing table. The return value is the resolution, not a vote."""
    resolutions: list[dict[str, Any]] = []
    phi_blocks = _phi_blocks(facts)
    phi_active = bool(phi_blocks)
    if phi_active:
        resolutions.append(
            {
                "trigger_id": TRIGGER_PHI,
                "arbiter": CLAIRE,
                "rule": PHI_RULE,
                "blocks": phi_blocks,
                "hard_stop": True,
                "applied": True,
                "source": "structured_state",
            }
        )
    clause_blocks = _clause_blocks(facts)
    if clause_blocks:
        resolutions.append(
            {
                "trigger_id": TRIGGER_CLAUSE,
                "arbiter": CLAIRE,
                "rule": CLAUSE_RULE,
                "blocks": clause_blocks,
                "hard_stop": False,
                "applied": True,
                "source": "structured_state",
            }
        )
    if _capacity_gap(facts):
        resolutions.append(
            {
                "trigger_id": TRIGGER_CAPACITY,
                "arbiter": TOM,
                "rule": CAPACITY_RULE,
                "blocks": [] if phi_active else ["revenue", "clinical"],
                "hard_stop": False,
                "applied": not phi_active,
                "source": "structured_state",
            }
        )
    return resolutions


def hold_messages(department_id: str, resolutions: list[dict[str, Any]]) -> list[str]:
    messages: list[str] = []
    for item in resolutions:
        if department_id in (item.get("blocks") or []):
            messages.append(f"{item.get('arbiter')}: {item.get('rule')}")
    return messages


def document_blocked(resolutions: list[dict[str, Any]]) -> bool:
    for item in resolutions:
        if item.get("hard_stop"):
            return True
        if item.get("applied") and item.get("blocks"):
            return True
    return False
