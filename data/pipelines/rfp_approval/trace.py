"""One trace row per node: agent, input, output, and timestamp."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from data.pipelines.rfp_intake.phi import redact


def trace_event(
    *,
    agent: str,
    node: str,
    incoming: dict[str, Any],
    outgoing: dict[str, Any],
    thread_id: str,
) -> dict[str, str]:
    safe_in, _in_phi = redact(json.dumps(incoming, default=str)[:2000])
    safe_out, _out_phi = redact(json.dumps(outgoing, default=str)[:2000])
    return {
        "agent": agent,
        "node": node,
        "input": safe_in,
        "output": safe_out,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "thread_id": thread_id,
    }
