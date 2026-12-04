"""Final proposal. Built only from approved, redacted sections."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from data.pipelines.rfp_intake.departments import DEPARTMENT_IDS, DEPARTMENTS
from data.pipelines.rfp_intake.phi import contains_phi, redact

from .facts import TOM, build_facts


def _currency(metadata: dict[str, Any]) -> str:
    country = str(metadata.get("client_country") or "")
    if country == "US":
        return "USD"
    if country == "UK":
        return "GBP"
    return str(metadata.get("currency") or "")


def build_document(context: dict[str, Any]) -> dict[str, Any] | None:
    metadata = context.get("metadata") or {}
    by_id = {
        str(section.get("department_id") or ""): section
        for section in (context.get("sections") or [])
    }
    if any(str((by_id.get(department_id) or {}).get("approval_status") or "") != "approved" for department_id in DEPARTMENT_IDS):
        return None
    if any(bool((by_id.get(department_id) or {}).get("contains_phi")) for department_id in DEPARTMENT_IDS):
        return None
    facts = build_facts(context)
    currency = _currency(metadata)
    population = facts.get("covered_population")
    original = metadata.get("covered_population")
    generated_at = datetime.now(timezone.utc).isoformat()
    client = str(metadata.get("client_name") or "The client")
    country = str(metadata.get("client_country") or "")
    program = str(metadata.get("program_type") or "").replace("_", " ")
    lines = [
        "# HealthCore institutional proposal",
        "",
        f"Client: {client}",
        f"Country: {country}",
        f"Program: {program}",
        f"Currency: {currency}",
    ]
    if isinstance(original, int) and isinstance(population, int) and population != original:
        lines.append(
            f"Covered population: {population}. "
            f"{TOM} reduced it from {original} so clinic capacity can cover the contract."
        )
    elif population is not None:
        lines.append(f"Covered population: {population}.")
    else:
        lines.append("Covered population: not stated.")
    lines.append("")
    stored_sections: list[dict[str, Any]] = []
    for department_id in DEPARTMENT_IDS:
        section = by_id[department_id]
        owner = DEPARTMENTS[department_id]
        draft, found = redact(str(section.get("draft_content") or ""))
        if found or contains_phi(draft):
            return None
        approver = str(section.get("approver") or owner.owner_name)
        approved_at = str(section.get("approved_at") or "")
        lines.extend(
            [
                f"## {owner.name}",
                f"Approved by {approver} at {approved_at}.",
                "",
                draft,
                "",
            ]
        )
        stored_sections.append(
            {
                "department_id": department_id,
                "owner_name": approver,
                "approver": approver,
                "approved_at": approved_at,
                "content": draft,
            }
        )
    lines.append(f"Generated at {generated_at}.")
    lines.append("Compliance approval is included. No patient identifier is included.")
    body = "\n".join(lines)
    if contains_phi(body):
        return None
    return {
        "ticket_id": str(context.get("ticket_id") or ""),
        "client_name": client,
        "client_country": country,
        "program_type": str(metadata.get("program_type") or ""),
        "currency": currency,
        "covered_population": population,
        "sections": stored_sections,
        "body_markdown": body,
        "generated_at": generated_at,
    }
