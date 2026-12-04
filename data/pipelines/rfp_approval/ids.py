"""Checkpoint thread ids. One ticket never shares a thread with another."""

from __future__ import annotations

import os

DEFAULT_APPROVAL_ITERATIONS = 2


def approval_iteration_limit() -> int:
    raw = os.getenv("RFP_APPROVAL_MAX_ITERATIONS", str(DEFAULT_APPROVAL_ITERATIONS)).strip()
    try:
        return max(int(raw), 1)
    except ValueError:
        return DEFAULT_APPROVAL_ITERATIONS


def parent_thread(ticket_id: str) -> str:
    return f"rfp-{ticket_id}"


def branch_thread(ticket_id: str, department_id: str) -> str:
    return f"rfp-{ticket_id}:{department_id}"


def thread_config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}
