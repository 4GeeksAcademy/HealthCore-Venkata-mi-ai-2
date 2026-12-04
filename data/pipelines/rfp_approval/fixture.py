"""Seed a Part 1 ticket and, when asked, run Parts 2 and 3 offline."""

from __future__ import annotations

import uuid
from typing import Any

from data.pipelines.rfp_intake.departments import DEPARTMENTS
from data.pipelines.rfp_intake.errors import ModelUnavailable
from data.pipelines.rfp_intake import store


def default_drafts(country: str) -> dict[str, str]:
    if country == "UK":
        compliance = (
            "Claire Whitfield requires a Data Processing Agreement (DPA) "
            "that references UK GDPR."
        )
        revenue = "HealthCore quotes this proposal in GBP."
    else:
        compliance = (
            "Claire Whitfield requires a Business Associate Agreement (BAA) under HIPAA."
        )
        revenue = "HealthCore quotes this proposal in USD."
    return {
        "revenue": revenue,
        "clinical": "Dr. Marcus Reid reviews which clinics can cover the contract.",
        "compliance": compliance,
    }


def seed_intake(
    ticket_id: str,
    *,
    country: str = "US",
    currency: str = "USD",
    population: int | None = 800,
    client: str = "Meridian Manufacturing",
    guard: str = "",
    phi: bool = False,
    claims: dict[str, dict[str, Any]] | None = None,
) -> None:
    if country == "UK":
        compliance_aspects = ["The partnership must comply with UK GDPR."]
    else:
        compliance_aspects = [
            "Vendor must execute a Business Associate Agreement (BAA) in compliance with HIPAA."
        ]
    aspects = {
        "revenue": ["Pricing will be evaluated separately."],
        "clinical": ["Clinical capacity and staffing plan are required."],
        "compliance": compliance_aspects,
    }
    sections = []
    for department_id in ("revenue", "clinical", "compliance"):
        owner = DEPARTMENTS[department_id]
        sections.append(
            {
                "department_id": department_id,
                "owner_name": owner.owner_name,
                "owner_role": owner.owner_role,
                "key_aspects": aspects[department_id],
                "open_questions": [],
                "claims": dict((claims or {}).get(department_id) or {}),
                "contains_phi": False,
            }
        )
    metadata = {
        "client_name": client,
        "client_country": country,
        "program_type": "occupational_health" if country == "US" else "referral_network",
        "covered_population": population,
        "deadline": "August 23, 2026",
        "budget_range": "",
        "currency": currency,
        "departments_needed": ["revenue", "clinical", "compliance"],
        "open_questions": [],
    }
    handoff = {
        "ticket_id": ticket_id,
        "part": 1,
        "next": "part2_drafting",
        "phi_detected": phi,
        "part2_guard": guard,
        "metadata": metadata,
        "sections": sections,
        "conflicts": [{"field": "covered_population", "resolution": "unresolved_for_part3"}],
        "sales_summary": f"{client} asked for a proposal.",
        "summary_source": "structured",
    }
    store.insert_analyzing(ticket_id=ticket_id, original_filename="request.pdf")
    store.save_complete(
        ticket_id,
        phi_detected=phi,
        readability={"word_count": 40, "estimated_tokens": 40, "cost_band": "low"},
        metadata=metadata,
        sections=sections,
        handoff=handoff,
    )


def seed_evaluated(
    ticket_id: str,
    *,
    country: str = "US",
    currency: str = "USD",
    population: int | None = 800,
    client: str = "Meridian Manufacturing",
    guard: str = "",
    phi: bool = False,
    drafts: dict[str, str] | None = None,
    claims: dict[str, dict[str, Any]] | None = None,
    phi_departments: set[str] | None = None,
    final_status: str = "under_evaluation",
    part2_outcome: str = "passed",
) -> None:
    """Part 1 row plus Part 2 drafts, without running the response graph."""
    seed_intake(
        ticket_id,
        country=country,
        currency=currency,
        population=population,
        client=client,
        guard=guard,
        phi=phi,
        claims=claims,
    )
    chosen = drafts or default_drafts(country)
    flagged = phi_departments or set()
    sections = []
    for department_id in ("revenue", "clinical", "compliance"):
        contains = department_id in flagged or bool(guard)
        evaluation = {
            "overall_pass": not contains,
            "feedback_for_generator": "",
            "compliance": {"pass": not contains, "violations": [], "rule_ids": []},
            "contains_phi": contains,
            "review_state": "needs_human_review" if contains else "passed",
        }
        sections.append(
            {
                "department_id": department_id,
                "draft_content": chosen.get(department_id, ""),
                "evaluation_results": evaluation,
                "contains_phi": contains,
            }
        )
    store.save_response(
        ticket_id,
        final_status=final_status,
        part2_outcome=part2_outcome,
        sections=sections,
        iteration_limit=2,
    )


def run_fixture() -> dict[str, Any]:
    """Intake-shaped ticket, Part 2 offline, then simulated approval of every owner."""
    from data.pipelines.rfp_response.graph import ResponseDeps
    from data.pipelines.rfp_response.runner import execute_response

    from .runner import execute_approval, resume_department

    ticket_id = f"e2e-{uuid.uuid4().hex[:8]}"
    seed_intake(ticket_id)

    def offline(_system: str, _user: str) -> dict:
        raise ModelUnavailable("offline")

    execute_response(ticket_id, deps=ResponseDeps(complete_json=offline, max_rounds=2))
    execute_approval(ticket_id)
    for department_id in ("revenue", "clinical", "compliance"):
        resume_department(ticket_id, department_id, {"action": "approve", "note": ""})
    view = store.ticket_view(ticket_id, stale_after_seconds=900)
    return view or {}
