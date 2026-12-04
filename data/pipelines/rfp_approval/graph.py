"""Parent graph plus one interruptible branch per department."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.errors import GraphInterrupt
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from data.pipelines.rfp_intake.departments import DEPARTMENT_IDS, DEPARTMENTS
from data.pipelines.rfp_intake.errors import ModelUnavailable

from .checkpoints import get_saver
from .decisions import ApprovalRejected, validate_decision
from .facts import build_facts, hold_messages, resolve_triggers
from .ids import approval_iteration_limit, branch_thread, parent_thread, thread_config
from .packet import make_packet
from . import persist
from .trace import trace_event


class ParentState(TypedDict, total=False):
    ticket_id: str
    trace: Annotated[list[dict[str, Any]], operator.add]
    resolutions: list[dict[str, Any]]
    opened: list[str]


class BranchState(TypedDict, total=False):
    ticket_id: str
    department_id: str
    change_rounds: int
    max_rounds: int
    packet: dict[str, Any]
    decision: dict[str, Any]
    note: str
    route: str
    approval_status: str
    trace: Annotated[list[dict[str, Any]], operator.add]


def _section(context: dict[str, Any], department_id: str) -> dict[str, Any]:
    for section in context.get("sections") or []:
        if section.get("department_id") == department_id:
            return section
    return {}


def _log(ticket_id: str, event: dict[str, str]) -> dict[str, str]:
    persist.append_event(ticket_id, event)
    return event


def load_handoff(state: ParentState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    context = persist.load_context(ticket_id)
    if context is None or not (context.get("handoff") or {}).get("evaluation_closed"):
        raise ValueError("not_approvable")
    if context.get("status") not in {"under_evaluation", "needs_human_review", "waiting_for_approval"}:
        raise ValueError("not_approvable")
    event = _log(
        ticket_id,
        trace_event(
            agent="approval_coordinator",
            node="load_handoff",
            incoming={"ticket_id": ticket_id},
            outgoing={"status": str(context.get("status") or "")},
            thread_id=parent_thread(ticket_id),
        ),
    )
    return {"trace": [event]}


def mark_waiting(state: ParentState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    if not persist.mark_waiting(ticket_id):
        raise ValueError("not_approvable")
    event = _log(
        ticket_id,
        trace_event(
            agent="approval_coordinator",
            node="mark_waiting",
            incoming={"ticket_id": ticket_id},
            outgoing={"status": "waiting_for_approval"},
            thread_id=parent_thread(ticket_id),
        ),
    )
    return {"trace": [event]}


def arbitrate(state: ParentState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    context = persist.load_context(ticket_id)
    if context is None:
        raise ValueError("not_approvable")
    facts = build_facts(context)
    resolutions = resolve_triggers(facts)
    persist.write_arbitration(ticket_id, resolutions)
    event = _log(
        ticket_id,
        trace_event(
            agent="arbiter",
            node="arbitrate",
            incoming=facts,
            outgoing={"resolutions": resolutions},
            thread_id=parent_thread(ticket_id),
        ),
    )
    return {"trace": [event], "resolutions": resolutions}


def _checkpoint_values(graph: Any, thread_id: str) -> dict[str, Any]:
    try:
        snapshot = graph.get_state(thread_config(thread_id))
    except Exception:
        return {}
    values = getattr(snapshot, "values", None) or {}
    return dict(values)


def open_branches(state: ParentState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    branch = build_branch()
    opened: list[str] = []
    for department_id in DEPARTMENT_IDS:
        thread_id = branch_thread(ticket_id, department_id)
        if not _checkpoint_values(branch, thread_id):
            initial = {
                "ticket_id": ticket_id,
                "department_id": department_id,
                "change_rounds": 0,
                "max_rounds": approval_iteration_limit(),
                "approval_status": "pending",
                "note": "",
                "route": "",
            }
            try:
                branch.invoke(initial, thread_config(thread_id))
            except GraphInterrupt:
                pass
        opened.append(thread_id)
    event = _log(
        ticket_id,
        trace_event(
            agent="approval_coordinator",
            node="open_branches",
            incoming={"ticket_id": ticket_id},
            outgoing={"threads": opened},
            thread_id=parent_thread(ticket_id),
        ),
    )
    return {"trace": [event], "opened": opened}


def converge(state: ParentState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    event = trace_event(
        agent="approval_coordinator",
        node="converge",
        incoming={"ticket_id": ticket_id},
        outgoing={"source": "parent"},
        thread_id=parent_thread(ticket_id),
    )
    done = persist.store_final_document(ticket_id, event)
    event = dict(event)
    event["output"] = '{"done": ' + ("true" if done else "false") + "}"
    return {"trace": [event]}


def build_parent() -> Any:
    graph = StateGraph(ParentState)
    graph.add_node("load_handoff", load_handoff)
    graph.add_node("mark_waiting", mark_waiting)
    graph.add_node("arbitrate", arbitrate)
    graph.add_node("open_branches", open_branches)
    graph.add_node("converge", converge)
    graph.add_edge(START, "load_handoff")
    graph.add_edge("load_handoff", "mark_waiting")
    graph.add_edge("mark_waiting", "arbitrate")
    graph.add_edge("arbitrate", "open_branches")
    graph.add_edge("open_branches", "converge")
    graph.add_edge("converge", END)
    return graph.compile(checkpointer=get_saver())


def present(state: BranchState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    department_id = str(state.get("department_id") or "")
    context = persist.load_context(ticket_id)
    if context is None or department_id not in DEPARTMENT_IDS:
        raise ValueError("not_approvable")
    rounds = int(state.get("change_rounds") or 0)
    limit = int(state.get("max_rounds") or approval_iteration_limit())
    packet = make_packet(
        context,
        department_id,
        change_rounds=rounds,
        change_limit=limit,
    )
    resolutions = resolve_triggers(build_facts(context))
    persist.write_arbitration(ticket_id, resolutions)
    event = _log(
        ticket_id,
        trace_event(
            agent="department_approval",
            node="present",
            incoming={"department_id": department_id, "change_rounds": rounds},
            outgoing={
                "owner_name": packet["owner_name"],
                "holds": packet["holds"],
                "draft_excerpt": str(packet["draft"])[:400],
            },
            thread_id=branch_thread(ticket_id, department_id),
        ),
    )
    return {"packet": packet, "max_rounds": limit, "trace": [event]}


def await_decision(state: BranchState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    department_id = str(state.get("department_id") or "")
    packet = dict(state.get("packet") or {})
    raw = interrupt(packet)
    decision = dict(raw) if isinstance(raw, dict) else {}
    event = _log(
        ticket_id,
        trace_event(
            agent="department_approval",
            node="await_decision",
            incoming={"department_id": department_id, "error": str(packet.get("error") or "")},
            outgoing={
                "action": str(decision.get("action") or ""),
                "note": str(decision.get("note") or "")[:500],
            },
            thread_id=branch_thread(ticket_id, department_id),
        ),
    )
    return {"decision": decision, "trace": [event]}


def _reject_packet(state: BranchState, message: str) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    department_id = str(state.get("department_id") or "")
    context = persist.load_context(ticket_id) or {}
    packet = make_packet(
        context,
        department_id,
        change_rounds=int(state.get("change_rounds") or 0),
        change_limit=int(state.get("max_rounds") or approval_iteration_limit()),
        error=message,
    )
    event = _log(
        ticket_id,
        trace_event(
            agent="department_approval",
            node="apply_decision",
            incoming={"department_id": department_id, "action": str((state.get("decision") or {}).get("action") or "")},
            outgoing={"accepted": False, "error": message},
            thread_id=branch_thread(ticket_id, department_id),
        ),
    )
    return {"route": "await_decision", "packet": packet, "trace": [event]}


def apply_decision(state: BranchState) -> dict:
    ticket_id = str(state.get("ticket_id") or "")
    department_id = str(state.get("department_id") or "")
    try:
        clean = validate_decision(state.get("decision") or {}, department_id=department_id)
    except ApprovalRejected:
        return _reject_packet(state, "Choose approve, reject, or request changes.")
    context = persist.load_context(ticket_id)
    if context is None:
        raise ValueError("not_approvable")
    facts = build_facts(context)
    resolutions = resolve_triggers(facts)
    holds = hold_messages(department_id, resolutions)
    action = clean["action"]
    rounds = int(state.get("change_rounds") or 0)
    limit = int(state.get("max_rounds") or approval_iteration_limit())
    if action in {"reject", "request_changes"}:
        if facts.get("phi_hold"):
            return _reject_packet(
                state,
                "Claire Whitfield must clear the patient-information hold before a new draft is written.",
            )
        if rounds >= limit:
            persist.mark_exhausted(ticket_id, department_id)
            event = _log(
                ticket_id,
                trace_event(
                    agent="department_approval",
                    node="apply_decision",
                    incoming={"department_id": department_id, "change_rounds": rounds, "limit": limit},
                    outgoing={"approval_status": "changes_exhausted"},
                    thread_id=branch_thread(ticket_id, department_id),
                ),
            )
            return {"route": "end", "approval_status": "changes_exhausted", "trace": [event]}
        persist.apply_numbers(ticket_id, department_id, clean)
        event = _log(
            ticket_id,
            trace_event(
                agent="department_approval",
                node="apply_decision",
                incoming={"department_id": department_id, "action": action},
                outgoing={"route": "revise_section"},
                thread_id=branch_thread(ticket_id, department_id),
            ),
        )
        return {"route": "revise_section", "note": clean.get("note") or "", "trace": [event]}
    section = _section(context, department_id)
    reasons = list(holds)
    if not str(section.get("draft_content") or "").strip():
        reasons.append("This section has no draft to approve.")
    if reasons:
        return _reject_packet(state, reasons[0])
    persist.mark_approved(ticket_id, department_id)
    event = _log(
        ticket_id,
        trace_event(
            agent="department_approval",
            node="apply_decision",
            incoming={"department_id": department_id, "action": "approve"},
            outgoing={"approval_status": "approved", "approver": DEPARTMENTS[department_id].owner_name},
            thread_id=branch_thread(ticket_id, department_id),
        ),
    )
    return {"route": "end", "approval_status": "approved", "trace": [event]}


def revise_section(state: BranchState) -> dict:
    from data.pipelines.rfp_response import generators
    from data.pipelines.rfp_response.evaluators import evaluate_section

    ticket_id = str(state.get("ticket_id") or "")
    department_id = str(state.get("department_id") or "")
    context = persist.load_context(ticket_id)
    if context is None:
        raise ValueError("not_approvable")
    section = _section(context, department_id)
    note = str(state.get("note") or "").strip()
    feedback = note or "Revise this section using the HealthCore briefing."

    def offline(_system: str, _user: str) -> dict:
        raise ModelUnavailable("approval_template")

    draft = generators.generate_section(
        department_id,
        metadata=dict(context.get("metadata") or {}),
        section=section,
        feedback=feedback,
        complete=offline,
    )
    evaluation = evaluate_section(
        draft,
        department_id=department_id,
        metadata=dict(context.get("metadata") or {}),
        key_aspects=list(section.get("key_aspects") or []),
    )
    persist.write_draft(ticket_id, department_id, draft, evaluation)
    rounds = int(state.get("change_rounds") or 0) + 1
    event = _log(
        ticket_id,
        trace_event(
            agent="department_generator",
            node="revise_section",
            incoming={"department_id": department_id, "feedback": feedback[:500]},
            outgoing={"change_rounds": rounds, "overall_pass": bool(evaluation.get("overall_pass"))},
            thread_id=branch_thread(ticket_id, department_id),
        ),
    )
    return {"change_rounds": rounds, "trace": [event]}


def _route_apply(state: BranchState) -> str:
    return str(state.get("route") or "end")


def build_branch() -> Any:
    graph = StateGraph(BranchState)
    graph.add_node("present", present)
    graph.add_node("await_decision", await_decision)
    graph.add_node("apply_decision", apply_decision)
    graph.add_node("revise_section", revise_section)
    graph.add_edge(START, "present")
    graph.add_edge("present", "await_decision")
    graph.add_edge("await_decision", "apply_decision")
    graph.add_conditional_edges(
        "apply_decision",
        _route_apply,
        {
            "await_decision": "await_decision",
            "revise_section": "revise_section",
            "end": END,
        },
    )
    graph.add_edge("revise_section", "present")
    return graph.compile(checkpointer=get_saver())


def node_names(graph: Any) -> set[str]:
    nodes = getattr(graph, "nodes", {})
    if isinstance(nodes, dict):
        return set(nodes)
    return set()
