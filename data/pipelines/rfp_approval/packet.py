"""The minimum a department owner needs at the interrupt. Not the other drafts."""

from __future__ import annotations

from typing import Any

from data.pipelines.rfp_intake.departments import DEPARTMENTS
from data.pipelines.rfp_intake.phi import redact

from .decisions import ACTIONS
from .facts import build_facts, hold_messages, resolve_triggers


def _section(context: dict[str, Any], department_id: str) -> dict[str, Any]:
    for section in context.get("sections") or []:
        if section.get("department_id") == department_id:
            return section
    owner = DEPARTMENTS[department_id]
    return {
        "department_id": department_id,
        "owner_name": owner.owner_name,
        "owner_role": owner.owner_role,
        "draft_content": "",
        "evaluation": {},
        "key_aspects": [],
    }


def make_packet(
    context: dict[str, Any],
    department_id: str,
    *,
    change_rounds: int,
    change_limit: int,
    error: str = "",
) -> dict[str, Any]:
    section = _section(context, department_id)
    metadata = context.get("metadata") or {}
    evaluation = section.get("evaluation") or {}
    compliance = evaluation.get("compliance") or {}
    failed = [
        str(item.get("rule_id") or "")
        for item in (compliance.get("violations") or [])
        if item.get("rule_id")
    ]
    draft, _found = redact(str(section.get("draft_content") or ""))
    facts = build_facts(context)
    resolutions = resolve_triggers(facts)
    owner = DEPARTMENTS[department_id]
    population = facts.get("covered_population")
    if population is None:
        population = metadata.get("covered_population")
    return {
        "ticket_id": str(context.get("ticket_id") or ""),
        "department_id": department_id,
        "owner_name": str(section.get("owner_name") or owner.owner_name),
        "owner_role": str(section.get("owner_role") or owner.owner_role),
        "client_name": str(metadata.get("client_name") or ""),
        "client_country": str(metadata.get("client_country") or ""),
        "currency": str(metadata.get("currency") or ""),
        "program_type": str(metadata.get("program_type") or ""),
        "covered_population": population,
        "draft": draft,
        "evaluation_pass": bool(evaluation.get("overall_pass")),
        "feedback": str(evaluation.get("feedback_for_generator") or ""),
        "failed_rules": failed,
        "holds": hold_messages(department_id, resolutions),
        "change_rounds": change_rounds,
        "change_limit": change_limit,
        "actions": sorted(ACTIONS),
        "error": error,
    }
