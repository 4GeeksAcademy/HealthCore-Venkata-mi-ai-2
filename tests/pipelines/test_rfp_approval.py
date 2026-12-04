"""Part 3: interrupt per department, arbitration, and the final document."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from data.pipelines.rfp_approval.decisions import ApprovalRejected, validate_decision
from data.pipelines.rfp_approval.facts import resolve_triggers
from data.pipelines.rfp_approval.fixture import run_fixture, seed_evaluated
from data.pipelines.rfp_approval.graph import build_branch, build_parent, node_names
from data.pipelines.rfp_approval.ids import (
    DEFAULT_APPROVAL_ITERATIONS,
    branch_thread,
    parent_thread,
)
from data.pipelines.rfp_approval.runner import (
    execute_approval,
    interrupted_departments,
    prepare_resume,
    resume_department,
)
from data.pipelines.rfp_intake import service, store
from data.pipelines.rfp_approval.checkpoints import reset_checkpointer


@pytest.fixture
def approval_db(tmp_path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RFP_DATABASE_URL", "sqlite:///" + (tmp_path / "rfp.db").as_posix())
    monkeypatch.setenv("RFP_RAW_DIR", str(tmp_path / "raw"))
    monkeypatch.setenv("RFP_APPROVAL_STATE_DIR", str(tmp_path / "state"))
    reset_checkpointer()
    service.reset_engine()
    service.init_schema()
    yield
    reset_checkpointer()
    service.reset_engine()


def _view(ticket_id: str) -> dict:
    view = store.ticket_view(ticket_id, stale_after_seconds=900)
    assert view is not None
    return view


def _sections(ticket_id: str) -> dict:
    return {section["department_id"]: section for section in _view(ticket_id)["sections"]}


def _nodes(ticket_id: str, node: str) -> list[dict]:
    return [event for event in _view(ticket_id)["approval_trace"] if event["node"] == node]


def _blank_facts() -> dict:
    empty = {
        "contains_phi": False,
        "has_baa": False,
        "has_dpa": False,
        "has_uk_gdpr": False,
        "committed_capacity": None,
    }
    return {
        "client_country": "US",
        "covered_population": 800,
        "phi_hold": False,
        "sections": {
            "revenue": dict(empty),
            "clinical": dict(empty),
            "compliance": dict(empty),
        },
    }


def test_iteration_limit_constant_is_in_code() -> None:
    assert DEFAULT_APPROVAL_ITERATIONS == 2


def test_thread_ids_are_namespaced_by_ticket_and_department() -> None:
    assert parent_thread("ticket-a") == "rfp-ticket-a"
    assert branch_thread("ticket-a", "clinical") == "rfp-ticket-a:clinical"
    assert parent_thread("ticket-a") != parent_thread("ticket-b")
    assert branch_thread("ticket-a", "revenue") != branch_thread("ticket-b", "revenue")


def test_graph_has_interrupt_and_arbiter_nodes(approval_db) -> None:
    assert {"load_handoff", "mark_waiting", "arbitrate", "open_branches", "converge"} <= node_names(
        build_parent()
    )
    assert "await_decision" in node_names(build_branch())


def test_arbiter_uses_structured_facts_and_named_owners() -> None:
    facts = _blank_facts()
    facts["sections"]["compliance"]["contains_phi"] = True
    facts["sections"]["clinical"]["committed_capacity"] = 200
    facts["sections"]["compliance"]["has_baa"] = False
    resolutions = resolve_triggers(facts)
    by_id = {item["trigger_id"]: item for item in resolutions}
    assert list(by_id)[0] == "phi-detected"
    assert by_id["phi-detected"]["arbiter"] == "Claire Whitfield"
    assert by_id["phi-detected"]["hard_stop"] is True
    assert by_id["phi-detected"]["source"] == "structured_state"
    assert by_id["baa-dpa-mismatch"]["arbiter"] == "Claire Whitfield"
    assert by_id["capacity-vs-population"]["arbiter"] == "Tom Callahan"
    assert by_id["capacity-vs-population"]["applied"] is False
    assert "draft" not in str(facts)


def test_interrupt_resume_does_not_restart_the_parent(approval_db) -> None:
    seed_evaluated("resume-us")
    assert execute_approval("resume-us") == "waiting_for_approval"
    assert set(interrupted_departments("resume-us")) == {"revenue", "clinical", "compliance"}
    loads = len(_nodes("resume-us", "load_handoff"))
    assert loads == 1
    status = resume_department("resume-us", "revenue", {"action": "approve", "note": ""})
    assert status == "waiting_for_approval"
    assert len(_nodes("resume-us", "load_handoff")) == loads
    assert "revenue" not in interrupted_departments("resume-us")
    assert "clinical" in interrupted_departments("resume-us")
    assert _sections("resume-us")["revenue"]["approver"] == "Tom Callahan"
    assert _sections("resume-us")["revenue"]["approval_status"] == "approved"
    assert _view("resume-us")["final_document"] is None
    for event in _view("resume-us")["approval_trace"]:
        assert event["agent"]
        assert event["node"]
        assert event["input"]
        assert event["output"]
        assert event["timestamp"]
        assert event["thread_id"].startswith("rfp-resume-us")


def test_approve_clinical_while_revenue_stays_interrupted(approval_db) -> None:
    seed_evaluated("alpha")
    seed_evaluated("beta")
    execute_approval("alpha")
    execute_approval("beta")
    assert interrupted_departments("alpha") == ["revenue", "clinical", "compliance"]
    assert interrupted_departments("beta") == ["revenue", "clinical", "compliance"]
    beta_trace = list(_view("beta")["approval_trace"])
    resume_department("alpha", "clinical", {"action": "approve"})
    assert interrupted_departments("alpha") == ["revenue", "compliance"]
    assert _sections("alpha")["clinical"]["approver"] == "Dr. Marcus Reid"
    assert _sections("alpha")["revenue"]["approval_status"] != "approved"
    assert _view("alpha")["status"] == "waiting_for_approval"
    assert _view("alpha")["final_document"] is None
    assert interrupted_departments("beta") == ["revenue", "clinical", "compliance"]
    assert _view("beta")["approval_trace"] == beta_trace
    assert _view("beta")["final_document"] is None
    resume_department("alpha", "revenue", {"action": "approve"})
    assert _view("alpha")["status"] == "waiting_for_approval"
    assert _view("alpha")["final_document"] is None
    resume_department("alpha", "compliance", {"action": "approve"})
    done = _view("alpha")
    assert done["status"] == "done"
    assert done["final_document"]["currency"] == "USD"
    assert "Tom Callahan" in done["final_document"]["body_markdown"]
    assert "Dr. Marcus Reid" in done["final_document"]["body_markdown"]
    assert "Claire Whitfield" in done["final_document"]["body_markdown"]
    assert "Business Associate Agreement" in done["final_document"]["body_markdown"]
    assert done["status_trail"][-2:] == ["waiting_for_approval", "done"]


def test_invalid_decision_does_not_resume(approval_db) -> None:
    seed_evaluated("guard-us")
    execute_approval("guard-us")
    waiting = interrupted_departments("guard-us")
    with pytest.raises(ApprovalRejected) as caught:
        prepare_resume("guard-us", "revenue", {"action": "ship"})
    assert caught.value.code == "bad_action"
    assert interrupted_departments("guard-us") == waiting
    with pytest.raises(ApprovalRejected) as number:
        validate_decision(
            {"action": "request_changes", "committed_capacity": 0},
            department_id="clinical",
        )
    assert number.value.code == "bad_number"


def test_change_loop_stops_at_the_iteration_limit(approval_db, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def spy(department_id: str, **_kwargs: object) -> str:
        calls.append(department_id)
        return "HealthCore quotes this proposal in USD. " * 20

    monkeypatch.setattr("data.pipelines.rfp_response.generators.generate_section", spy)
    seed_evaluated("limit-approval")
    execute_approval("limit-approval")
    for _ in range(3):
        resume_department(
            "limit-approval",
            "revenue",
            {"action": "request_changes", "note": "State the currency again."},
        )
    assert calls == ["revenue", "revenue"]
    assert _sections("limit-approval")["revenue"]["approval_status"] == "changes_exhausted"
    assert "revenue" not in interrupted_departments("limit-approval")
    assert _view("limit-approval")["status"] == "waiting_for_approval"
    assert _view("limit-approval")["final_document"] is None
    with pytest.raises(ApprovalRejected) as caught:
        resume_department(
            "limit-approval",
            "revenue",
            {"action": "request_changes", "note": "Once more."},
        )
    assert caught.value.code == "iteration_limit"
    assert _sections("limit-approval")["clinical"]["approval_status"] != "approved"


def test_phi_hold_blocks_the_document_and_the_generator(approval_db, monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> str:
        raise AssertionError("generator")

    monkeypatch.setattr("data.pipelines.rfp_response.generators.generate_section", forbidden)
    seed_evaluated(
        "phi-hold",
        guard="phi_review_required",
        phi=True,
        drafts={"revenue": "", "clinical": "", "compliance": ""},
        final_status="needs_human_review",
        part2_outcome="needs_human_review",
    )
    assert execute_approval("phi-hold") == "waiting_for_approval"
    triggers = {item["trigger_id"]: item for item in _view("phi-hold")["arbitration"]}
    assert triggers["phi-detected"]["arbiter"] == "Claire Whitfield"
    assert triggers["phi-detected"]["hard_stop"] is True
    resume_department("phi-hold", "compliance", {"action": "approve"})
    assert _sections("phi-hold")["compliance"]["approval_status"] != "approved"
    assert "compliance" in interrupted_departments("phi-hold")
    resume_department("phi-hold", "compliance", {"action": "request_changes", "note": "Rewrite it."})
    assert "compliance" in interrupted_departments("phi-hold")
    assert _view("phi-hold")["final_document"] is None
    assert _view("phi-hold")["status"] == "waiting_for_approval"


def test_clause_mismatch_refuses_approval_until_changes(approval_db, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def spy(department_id: str, **_kwargs: object) -> str:
        calls.append(department_id)
        return (
            "Claire Whitfield requires a Business Associate Agreement (BAA) under HIPAA. "
            * 5
        )

    monkeypatch.setattr("data.pipelines.rfp_response.generators.generate_section", spy)
    drafts = {
        "revenue": "HealthCore quotes this proposal in USD.",
        "clinical": "Dr. Marcus Reid reviews which clinics can cover the contract.",
        "compliance": "Privacy will be confirmed later.",
    }
    seed_evaluated("clause-us", drafts=drafts)
    execute_approval("clause-us")
    triggers = {item["trigger_id"]: item for item in _view("clause-us")["arbitration"]}
    assert triggers["baa-dpa-mismatch"]["arbiter"] == "Claire Whitfield"
    assert "compliance" in triggers["baa-dpa-mismatch"]["blocks"]
    resume_department("clause-us", "compliance", {"action": "approve"})
    assert _sections("clause-us")["compliance"]["approval_status"] != "approved"
    resume_department("clause-us", "compliance", {"action": "request_changes", "note": "Add the BAA."})
    assert calls == ["compliance"]
    assert "compliance" in interrupted_departments("clause-us")
    resume_department("clause-us", "compliance", {"action": "approve"})
    assert _sections("clause-us")["compliance"]["approval_status"] == "approved"
    assert _view("clause-us")["final_document"] is None


def test_capacity_conflict_uses_tom_and_blocks_until_the_gap_closes(approval_db) -> None:
    seed_evaluated(
        "capacity-us",
        claims={"clinical": {"committed_capacity": 100}},
    )
    execute_approval("capacity-us")
    triggers = {item["trigger_id"]: item for item in _view("capacity-us")["arbitration"]}
    assert triggers["capacity-vs-population"]["arbiter"] == "Tom Callahan"
    assert triggers["capacity-vs-population"]["applied"] is True
    assert triggers["capacity-vs-population"]["blocks"] == ["revenue", "clinical"]
    resume_department("capacity-us", "revenue", {"action": "approve"})
    assert _sections("capacity-us")["revenue"]["approval_status"] != "approved"
    resume_department(
        "capacity-us",
        "clinical",
        {"action": "request_changes", "note": "Cover the stated population.", "committed_capacity": 800},
    )
    resume_department("capacity-us", "clinical", {"action": "approve"})
    resume_department("capacity-us", "revenue", {"action": "approve"})
    resume_department("capacity-us", "compliance", {"action": "approve"})
    done = _view("capacity-us")
    assert done["status"] == "done"
    assert done["final_document"]["currency"] == "USD"
    assert "Jane Doe" not in done["final_document"]["body_markdown"]


def test_uk_document_uses_gbp_and_the_dpa(approval_db) -> None:
    seed_evaluated(
        "uk-doc",
        country="UK",
        currency="GBP",
        client="Thames Valley University",
        population=400,
    )
    execute_approval("uk-doc")
    for department_id in ("revenue", "clinical", "compliance"):
        resume_department("uk-doc", department_id, {"action": "approve"})
    done = _view("uk-doc")
    assert done["status"] == "done"
    body = done["final_document"]["body_markdown"]
    assert done["final_document"]["currency"] == "GBP"
    assert "Data Processing Agreement" in body
    assert "UK GDPR" in body
    assert "Claire Whitfield" in body


def test_fixture_runs_part1_state_through_the_final_document(approval_db) -> None:
    view = run_fixture()
    assert view["status"] == "done"
    assert view["part2_outcome"] == "passed"
    assert "drafting" in view["status_trail"]
    assert "under_evaluation" in view["status_trail"]
    assert "waiting_for_approval" in view["status_trail"]
    assert view["status_trail"][-1] == "done"
    assert view["conflicts"][0]["resolution"] == "unresolved_for_part3"
    assert view["metadata"]["client_name"] == "Meridian Manufacturing"
    document = view["final_document"]["body_markdown"]
    assert "Meridian Manufacturing" in document
    assert "USD" in document
    assert "Tom Callahan" in document
    assert "Dr. Marcus Reid" in document
    assert "Claire Whitfield" in document
    assert "Jane Doe" not in document
    assert len(_nodes(view["ticket_id"], "load_handoff")) == 1
    assert any(event["agent"] == "arbiter" for event in view["approval_trace"])
    threads = {event["thread_id"] for event in view["approval_trace"]}
    ticket_id = view["ticket_id"]
    assert parent_thread(ticket_id) in threads
    assert branch_thread(ticket_id, "revenue") in threads
    assert branch_thread(ticket_id, "clinical") in threads
    assert not any(thread.startswith("rfp-other") for thread in threads)
