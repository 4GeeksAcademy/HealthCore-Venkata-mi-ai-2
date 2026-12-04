"""Ticket writes for Part 3. Each public function holds the ticket lock once."""

from __future__ import annotations

import importlib.util
import logging
import sys
from pathlib import Path
from typing import Any

from sqlalchemy.exc import SQLAlchemyError
from sqlmodel import Session, select

from data.pipelines.rfp_intake.db import get_engine
from data.pipelines.rfp_intake.departments import DEPARTMENT_IDS, DEPARTMENTS
from data.pipelines.rfp_intake.errors import RfpStorageError
from data.pipelines.rfp_intake.models import RfpDepartmentSection, RfpFinalDocument, RfpMetadata, RfpTicket
from data.pipelines.rfp_intake.phi import contains_phi, redact
from data.pipelines.rfp_intake.store import ticket_lock, utcnow

from .document import build_document
from .facts import build_facts, document_blocked, hold_messages, resolve_triggers

_TRACE_CAP = 200
_APPROVAL_FROM = {"under_evaluation", "needs_human_review", "waiting_for_approval"}
logger = logging.getLogger(__name__)
_irreversible: Any = None


def _confirmation_module() -> Any:
    """Load the confirmation gate without importing the agent package init."""
    global _irreversible
    if _irreversible is not None:
        return _irreversible
    path = (
        Path(__file__).resolve().parents[3]
        / "services"
        / "knowledge_agent"
        / "guardrails"
        / "irreversible.py"
    )
    spec = importlib.util.spec_from_file_location("healthcore_irreversible", path)
    if spec is None or spec.loader is None:
        raise RfpStorageError("rfp_approval_finalize")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    _irreversible = module
    return module


def _require_final_document(confirmed: bool) -> None:
    try:
        _confirmation_module().require_human_confirmation("store_rfp_final_document", confirmed)
    except Exception as exc:
        if type(exc).__name__ == "ConfirmationRequired":
            raise
        logger.error("RFP confirmation gate failed (%s)", type(exc).__name__)
        raise RfpStorageError("rfp_approval_finalize") from exc


def _session() -> Session:
    try:
        return Session(get_engine())
    except SQLAlchemyError as exc:
        raise RfpStorageError("rfp_session") from exc


def _copy_handoff(row: RfpTicket) -> dict[str, Any]:
    return dict(row.handoff_json or {})


def _append_unlocked(row: RfpTicket, event: dict[str, Any]) -> None:
    handoff = _copy_handoff(row)
    trail = list(handoff.get("approval_trace") or [])
    trail.append(dict(event))
    if len(trail) > _TRACE_CAP:
        trail = trail[-_TRACE_CAP:]
    handoff["approval_trace"] = trail
    row.handoff_json = handoff


def _sections(session: Session, ticket_id: str) -> list[RfpDepartmentSection]:
    return list(
        session.exec(
            select(RfpDepartmentSection)
            .where(RfpDepartmentSection.ticket_id == ticket_id)
            .order_by(RfpDepartmentSection.id)
        )
    )


def _context_from(
    row: RfpTicket,
    meta: RfpMetadata | None,
    sections: list[RfpDepartmentSection],
) -> dict[str, Any]:
    packed_sections = []
    for section in sections:
        draft, found = redact(str(section.draft_content or ""))
        evaluation = dict(section.evaluation_results or {})
        flagged = bool(section.contains_phi or evaluation.get("contains_phi") or found)
        approved_at = ""
        if section.approved_at is not None:
            approved_at = section.approved_at.isoformat()
        packed_sections.append(
            {
                "department_id": section.department_id,
                "owner_name": section.owner_name,
                "owner_role": section.owner_role,
                "key_aspects": list(section.key_aspects or []),
                "open_questions": list(section.open_questions or []),
                "claims": dict(section.claims or {}),
                "draft_content": "" if flagged and found else draft,
                "contains_phi": flagged,
                "evaluation": evaluation,
                "approval_status": section.approval_status or "",
                "approver": section.approver or "",
                "approved_at": approved_at,
            }
        )
    metadata = {}
    if meta is not None:
        metadata = {
            "client_name": meta.client_name,
            "client_country": meta.client_country,
            "program_type": meta.program_type,
            "covered_population": meta.covered_population,
            "deadline": meta.deadline,
            "budget_range": meta.budget_range,
            "currency": meta.currency,
            "departments_needed": list(meta.departments_needed or []),
        }
    return {
        "ticket_id": row.ticket_id,
        "status": row.status,
        "phi_detected": bool(row.phi_detected),
        "handoff": _copy_handoff(row),
        "metadata": metadata,
        "sections": packed_sections,
    }


def load_context(ticket_id: str) -> dict[str, Any] | None:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None:
                    return None
                meta = session.get(RfpMetadata, ticket_id)
                return _context_from(row, meta, _sections(session, ticket_id))
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_load") from exc


def _section_row(sections: list[RfpDepartmentSection], department_id: str) -> RfpDepartmentSection | None:
    for section in sections:
        if section.department_id == department_id:
            return section
    return None


def _write_arbitration_unlocked(row: RfpTicket, resolutions: list[dict[str, Any]]) -> None:
    handoff = _copy_handoff(row)
    holds = {
        department_id: " ".join(hold_messages(department_id, resolutions))
        for department_id in DEPARTMENT_IDS
    }
    holds = {key: value for key, value in holds.items() if value}
    handoff["arbitration"] = list(resolutions)
    handoff["approval_holds"] = holds
    row.handoff_json = handoff


def append_event(ticket_id: str, event: dict[str, Any]) -> None:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None:
                    raise RfpStorageError("rfp_approval_trace")
                _append_unlocked(row, event)
                row.updated_at = utcnow()
                session.add(row)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_trace") from exc


def write_arbitration(ticket_id: str, resolutions: list[dict[str, Any]]) -> None:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None:
                    raise RfpStorageError("rfp_approval_arbitrate")
                _write_arbitration_unlocked(row, resolutions)
                row.updated_at = utcnow()
                session.add(row)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_arbitrate") from exc


def mark_waiting(ticket_id: str) -> bool:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None or row.status not in _APPROVAL_FROM:
                    return False
                handoff = _copy_handoff(row)
                if not handoff.get("evaluation_closed"):
                    return False
                if row.status != "waiting_for_approval":
                    trail = list(handoff.get("status_trail") or [])
                    trail.append("waiting_for_approval")
                    handoff["status_trail"] = trail
                    row.status = "waiting_for_approval"
                handoff["part"] = 3
                handoff["next"] = "part3_approval"
                row.handoff_json = handoff
                row.pipeline_error_code = None
                row.updated_at = utcnow()
                session.add(row)
                session.commit()
                return True
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_status") from exc


def apply_numbers(ticket_id: str, department_id: str, decision: dict[str, Any]) -> None:
    """Store Tom Callahan's figures. Capacity lives on the clinical section."""
    if department_id not in {"revenue", "clinical"}:
        return
    capacity = decision.get("committed_capacity")
    population = decision.get("covered_population")
    if capacity is None and population is None:
        return
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None:
                    raise RfpStorageError("rfp_approval_numbers")
                if isinstance(capacity, int):
                    clinical = _section_row(_sections(session, ticket_id), "clinical")
                    if clinical is None:
                        raise RfpStorageError("rfp_approval_numbers")
                    claims = dict(clinical.claims or {})
                    claims["committed_capacity"] = capacity
                    clinical.claims = claims
                    session.add(clinical)
                if isinstance(population, int):
                    handoff = _copy_handoff(row)
                    handoff["resolved_covered_population"] = population
                    row.handoff_json = handoff
                    session.add(row)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_numbers") from exc


def write_draft(
    ticket_id: str,
    department_id: str,
    draft: str,
    evaluation: dict[str, Any],
) -> None:
    stored, found = redact(draft)
    flagged = bool(found or evaluation.get("contains_phi") or contains_phi(stored))
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                section = _section_row(_sections(session, ticket_id), department_id)
                if section is None:
                    raise RfpStorageError("rfp_approval_draft")
                section.draft_content = "" if flagged and found else stored
                section.contains_phi = flagged
                section.evaluation_results = dict(evaluation)
                section.approval_status = "pending"
                session.add(section)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_draft") from exc


def mark_approved(ticket_id: str, department_id: str) -> None:
    owner = DEPARTMENTS[department_id]
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                section = _section_row(_sections(session, ticket_id), department_id)
                if section is None:
                    raise RfpStorageError("rfp_approval_sign")
                section.approval_status = "approved"
                section.approver = owner.owner_name
                section.approved_at = utcnow()
                session.add(section)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_sign") from exc


def mark_exhausted(ticket_id: str, department_id: str) -> None:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                section = _section_row(_sections(session, ticket_id), department_id)
                if section is None:
                    raise RfpStorageError("rfp_approval_limit")
                section.approval_status = "changes_exhausted"
                section.approver = None
                section.approved_at = None
                session.add(section)
                session.commit()
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_limit") from exc


def store_final_document(
    ticket_id: str,
    event: dict[str, Any] | None = None,
    *,
    confirmed: bool = True,
) -> bool:
    """Store the final document only after the human confirmation gate passes."""
    try:
        _require_final_document(confirmed)
    except Exception as exc:
        if type(exc).__name__ == "ConfirmationRequired":
            logger.info("RFP final document not stored (confirmation required)")
            return False
        raise
    return try_finalize(ticket_id, event, human_confirmed=confirmed)


def try_finalize(
    ticket_id: str,
    event: dict[str, Any] | None = None,
    *,
    human_confirmed: bool = True,
) -> bool:
    with ticket_lock(ticket_id):
        try:
            with _session() as session:
                row = session.get(RfpTicket, ticket_id)
                if row is None:
                    return False
                if row.status == "done":
                    return True
                meta = session.get(RfpMetadata, ticket_id)
                sections = _sections(session, ticket_id)
                context = _context_from(row, meta, sections)
                resolutions = resolve_triggers(build_facts(context))
                _write_arbitration_unlocked(row, resolutions)
                if event is not None:
                    _append_unlocked(row, event)
                ready = all(
                    (section.approval_status or "") == "approved" for section in sections
                ) and {section.department_id for section in sections} >= set(DEPARTMENT_IDS)
                if not ready or document_blocked(resolutions):
                    row.updated_at = utcnow()
                    session.add(row)
                    session.commit()
                    return False
                try:
                    _require_final_document(human_confirmed)
                except Exception as exc:
                    if type(exc).__name__ != "ConfirmationRequired":
                        raise
                    logger.info("RFP final document not stored (confirmation required)")
                    row.updated_at = utcnow()
                    session.add(row)
                    session.commit()
                    return False
                document = build_document(context)
                if document is None:
                    row.updated_at = utcnow()
                    session.add(row)
                    session.commit()
                    return False
                existing = session.get(RfpFinalDocument, ticket_id)
                if existing is None:
                    existing = RfpFinalDocument(ticket_id=ticket_id, generated_at=utcnow())
                existing.currency = str(document["currency"])
                existing.sections = list(document["sections"])
                existing.body_markdown = str(document["body_markdown"])
                existing.generated_at = utcnow()
                handoff = _copy_handoff(row)
                trail = list(handoff.get("status_trail") or [])
                trail.append("done")
                handoff["status_trail"] = trail
                handoff["part"] = 3
                handoff["next"] = "complete"
                handoff["final_document"] = {
                    "currency": document["currency"],
                    "generated_at": document["generated_at"],
                }
                row.handoff_json = handoff
                row.status = "done"
                row.updated_at = utcnow()
                session.add(existing)
                session.add(row)
                session.commit()
                return True
        except SQLAlchemyError as exc:
            raise RfpStorageError("rfp_approval_finalize") from exc
