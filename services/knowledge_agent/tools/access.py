"""Staff role boundary for agent tools.

A missing role means the caller is not an HTTP staff session (graph tests).
A staff session must set the role from the user row. Only manager and admin
may call ticket or inventory tools. Policy answers stay available to every
signed-in staff role.
"""

from __future__ import annotations

from contextvars import ContextVar

staff_tool_role: ContextVar[str | None] = ContextVar("healthcore_staff_tool_role", default=None)

TOOL_ROLES = frozenset({"manager", "admin"})


def staff_may_use_tools() -> bool:
    role = staff_tool_role.get()
    if role is None:
        return True
    return role in TOOL_ROLES
