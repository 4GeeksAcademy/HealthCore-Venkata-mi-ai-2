"""Guardrail for a human resume. Invalid payloads never enter the graph."""

from __future__ import annotations

from data.pipelines.rfp_intake.phi import redact

ACTIONS = frozenset({"approve", "reject", "request_changes"})
NOTE_LIMIT = 500
NUMBER_MIN = 1
NUMBER_MAX = 1_000_000


class ApprovalRejected(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _whole_number(value: object, code: str = "bad_number") -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ApprovalRejected(code)
    if value < NUMBER_MIN or value > NUMBER_MAX:
        raise ApprovalRejected(code)
    return value


def validate_decision(payload: object, *, department_id: str) -> dict:
    """Return a clean decision or raise ApprovalRejected before resume."""
    if not isinstance(payload, dict):
        raise ApprovalRejected("bad_action")
    action = str(payload.get("action") or "").strip()
    if action not in ACTIONS:
        raise ApprovalRejected("bad_action")
    stated = str(payload.get("department_id") or department_id).strip()
    if stated != department_id:
        raise ApprovalRejected("bad_department")
    note = str(payload.get("note") or "")
    if len(note) > NOTE_LIMIT:
        raise ApprovalRejected("bad_note")
    safe_note, _found = redact(note.strip())
    clean = {
        "action": action,
        "department_id": department_id,
        "note": safe_note,
    }
    if department_id in {"revenue", "clinical"}:
        capacity = _whole_number(payload.get("committed_capacity"))
        population = _whole_number(payload.get("covered_population"))
        if capacity is not None:
            clean["committed_capacity"] = capacity
        if population is not None:
            clean["covered_population"] = population
    return clean
