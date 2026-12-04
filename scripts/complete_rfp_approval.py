"""Run a HealthCore RFP from an intake-shaped ticket through the final document.

Default mode uses a temporary database and simulated approvals.
It does not read or write the project database.

    uv run python scripts/complete_rfp_approval.py

To resume an evaluation-closed ticket that is already stored:

    uv run python scripts/complete_rfp_approval.py --ticket-id TICKET_ID
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def _load_env() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    try:
        load_dotenv(REPO / ".env")
    except OSError:
        print("The local environment file could not be read.", file=sys.stderr)


def _print_document(view: dict) -> int:
    document = view.get("final_document") or {}
    body = str(document.get("body_markdown") or "")
    if view.get("status") != "done" or not body:
        print("The final document is not ready.", file=sys.stderr)
        return 2
    print(f"ticket_id={view.get('ticket_id')}")
    print("status=done")
    print(body)
    return 0


def _run_fixture() -> int:
    try:
        directory = Path(tempfile.mkdtemp(prefix="hc-rfp-approval-"))
    except OSError:
        print("A temporary workspace could not be created.", file=sys.stderr)
        return 1
    os.environ["RFP_DATABASE_URL"] = "sqlite:///" + (directory / "rfp.db").as_posix()
    os.environ["RFP_APPROVAL_STATE_DIR"] = str(directory / "state")
    os.environ["RFP_RAW_DIR"] = str(directory / "raw")
    from data.pipelines.rfp_approval.checkpoints import reset_checkpointer
    from data.pipelines.rfp_approval.fixture import run_fixture
    from data.pipelines.rfp_intake import service
    from data.pipelines.rfp_intake.errors import RfpStorageError

    reset_checkpointer()
    service.reset_engine()
    try:
        service.init_schema()
        view = run_fixture()
    except RfpStorageError:
        print("The approval fixture could not be saved.", file=sys.stderr)
        return 1
    return _print_document(view)


def _resume_existing(ticket_id: str) -> int:
    from data.pipelines.rfp_approval.decisions import ApprovalRejected
    from data.pipelines.rfp_approval.runner import (
        execute_approval,
        interrupted_departments,
        resume_department,
    )
    from data.pipelines.rfp_intake import service, store
    from data.pipelines.rfp_intake.errors import RfpStorageError

    try:
        service.init_schema()
        ticket = store.get_ticket(ticket_id)
    except RfpStorageError:
        print("RFP storage is not available.", file=sys.stderr)
        return 1
    if ticket is None:
        print("That ticket was not found.", file=sys.stderr)
        return 1
    if ticket.status in {"under_evaluation", "needs_human_review"}:
        try:
            execute_approval(ticket_id)
        except RfpStorageError:
            print("Approval could not be started.", file=sys.stderr)
            return 1
        except ValueError:
            print("That ticket is not ready for approval.", file=sys.stderr)
            return 1
    elif ticket.status not in {"waiting_for_approval", "done"}:
        print("That ticket is not ready for approval.", file=sys.stderr)
        return 1
    if ticket.status != "done":
        try:
            waiting = interrupted_departments(ticket_id)
        except RfpStorageError:
            print("Approval could not be read.", file=sys.stderr)
            return 1
        for department_id in waiting:
            try:
                resume_department(ticket_id, department_id, {"action": "approve", "note": ""})
            except ApprovalRejected:
                print("A department could not be approved. A hold is still open.", file=sys.stderr)
                return 2
            except RfpStorageError:
                print("That approval could not be saved.", file=sys.stderr)
                return 1
    try:
        view = store.ticket_view(ticket_id, stale_after_seconds=900) or {}
    except RfpStorageError:
        print("The ticket could not be read.", file=sys.stderr)
        return 1
    return _print_document(view)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Simulate HealthCore department approvals and print the final proposal."
    )
    parser.add_argument("--ticket-id", default="")
    args = parser.parse_args()
    _load_env()
    if args.ticket_id:
        return _resume_existing(args.ticket_id.strip())
    return _run_fixture()


if __name__ == "__main__":
    raise SystemExit(main())
