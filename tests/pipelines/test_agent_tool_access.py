"""Desk staff cannot invoke incident or inventory tools. Managers can."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from services.knowledge_agent.nodes import AgentDependencies, make_inventory_node, make_ticket_node  # noqa: E402
from services.knowledge_agent.tools.access import staff_tool_role  # noqa: E402
from services.knowledge_agent.tools.contracts import InventoryLookupOutput, TicketLookupOutput  # noqa: E402


def _deps(calls: list[str]) -> AgentDependencies:
    def ticket(_payload):
        calls.append("ticket")
        return TicketLookupOutput(status="ok")

    def inventory(_payload):
        calls.append("inventory")
        return InventoryLookupOutput(status="ok", endpoint="")

    return AgentDependencies(
        retrieve=lambda _question: [],
        generate_answer=lambda _question, _context: "",
        plan_sources=lambda _question: {
            "sources": [],
            "ticket_input": None,
            "inventory_input": None,
            "knowledge_question": None,
            "planner": "rules",
        },
        lookup_ticket=ticket,
        lookup_inventory=inventory,
    )


def test_desk_role_does_not_call_tools() -> None:
    calls: list[str] = []
    deps = _deps(calls)
    token = staff_tool_role.set("user")
    try:
        ticket = make_ticket_node(deps)(
            {"plan": {"ticket_input": {"ticket_id": "INC-0042"}}, "tool_results": []}
        )
        stock = make_inventory_node(deps)(
            {"plan": {"inventory_input": {"product_query": "gloves"}}, "tool_results": []}
        )
    finally:
        staff_tool_role.reset(token)
    assert calls == []
    assert ticket["tool_results"][-1]["status"] == "forbidden"
    assert stock["tool_results"][-1]["status"] == "forbidden"


def test_manager_role_calls_tools() -> None:
    calls: list[str] = []
    deps = _deps(calls)
    token = staff_tool_role.set("manager")
    try:
        ticket = make_ticket_node(deps)(
            {"plan": {"ticket_input": {"ticket_id": "INC-0042"}}, "tool_results": []}
        )
        stock = make_inventory_node(deps)(
            {"plan": {"inventory_input": {"product_query": "gloves"}}, "tool_results": []}
        )
    finally:
        staff_tool_role.reset(token)
    assert calls == ["ticket", "inventory"]
    assert ticket["tool_results"][-1]["status"] == "ok"
    assert stock["tool_results"][-1]["status"] == "ok"
