"""Start approval and resume one department. Resume does not rerun intake."""

from __future__ import annotations

import logging
import threading
from typing import Any

from langgraph.errors import GraphInterrupt
from langgraph.types import Command

from data.pipelines.rfp_intake.departments import DEPARTMENT_IDS
from data.pipelines.rfp_intake import store

from .decisions import ApprovalRejected, validate_decision
from .graph import build_branch, build_parent
from .ids import branch_thread, parent_thread, thread_config
from . import persist
from .trace import trace_event

logger = logging.getLogger("healthcore.rfp")
_GRAPH_LOCK = threading.Lock()


def _snapshot(graph: Any, thread_id: str) -> Any:
    try:
        return graph.get_state(thread_config(thread_id))
    except Exception:
        return None


def _values(snapshot: Any) -> dict[str, Any]:
    if snapshot is None:
        return {}
    return dict(getattr(snapshot, "values", None) or {})


def is_waiting(snapshot: Any) -> bool:
    if snapshot is None:
        return False
    next_nodes = tuple(getattr(snapshot, "next", ()) or ())
    if "await_decision" in next_nodes:
        return True
    if getattr(snapshot, "interrupts", None):
        return True
    for task in getattr(snapshot, "tasks", None) or ():
        if getattr(task, "interrupts", None):
            return True
    return False


def approval_started(ticket_id: str) -> bool:
    return bool(_values(_snapshot(build_parent(), parent_thread(ticket_id))))


def interrupted_departments(ticket_id: str) -> list[str]:
    branch = build_branch()
    waiting: list[str] = []
    for department_id in DEPARTMENT_IDS:
        snapshot = _snapshot(branch, branch_thread(ticket_id, department_id))
        if is_waiting(snapshot):
            waiting.append(department_id)
    return waiting


def prepare_resume(ticket_id: str, department_id: str, payload: object) -> dict[str, Any]:
    """Validate and confirm the branch is still interrupted. Does not resume it."""
    if department_id not in DEPARTMENT_IDS:
        raise ApprovalRejected("bad_department")
    clean = validate_decision(payload, department_id=department_id)
    context = persist.load_context(ticket_id)
    if context is None:
        raise KeyError(ticket_id)
    if context.get("status") != "waiting_for_approval":
        raise ApprovalRejected("not_waiting")
    snapshot = _snapshot(build_branch(), branch_thread(ticket_id, department_id))
    if str(_values(snapshot).get("approval_status") or "") == "changes_exhausted":
        raise ApprovalRejected("iteration_limit")
    if not is_waiting(snapshot):
        raise ApprovalRejected("not_interrupted")
    return clean


def execute_approval(ticket_id: str) -> str:
    """Open each department interrupt. A second call does not restart the parent."""
    with _GRAPH_LOCK:
        parent = build_parent()
        thread_id = parent_thread(ticket_id)
        if not _values(_snapshot(parent, thread_id)):
            try:
                parent.invoke({"ticket_id": ticket_id}, thread_config(thread_id))
            except GraphInterrupt:
                pass
            except ValueError:
                logger.error("rfp approval skipped ticket_id=%s", ticket_id)
                raise
            except Exception as exc:
                logger.error(
                    "rfp approval failed ticket_id=%s error_type=%s",
                    ticket_id,
                    type(exc).__name__,
                )
                raise
        current = store.get_ticket(ticket_id)
        return current.status if current is not None else "skipped"


def resume_department(ticket_id: str, department_id: str, payload: object) -> str:
    """Resume one branch from its interrupt. Other branches stay where they are."""
    with _GRAPH_LOCK:
        clean = prepare_resume(ticket_id, department_id, payload)
        branch = build_branch()
        try:
            branch.invoke(Command(resume=clean), thread_config(branch_thread(ticket_id, department_id)))
        except GraphInterrupt:
            pass
        event = trace_event(
            agent="approval_coordinator",
            node="converge",
            incoming={"ticket_id": ticket_id, "department_id": department_id},
            outgoing={"resumed": department_id},
            thread_id=parent_thread(ticket_id),
        )
        persist.store_final_document(ticket_id, event)
        current = store.get_ticket(ticket_id)
        return current.status if current is not None else "skipped"
