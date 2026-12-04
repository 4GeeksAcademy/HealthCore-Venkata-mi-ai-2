"""SSE wire frames. One named event and one JSON data line."""

from __future__ import annotations

import json
from typing import Any


def encode_frame(*, event_id: int, event: str, data: dict[str, Any]) -> str:
    payload = json.dumps(data, separators=(",", ":"), default=str)
    return f"id: {event_id}\nevent: {event}\ndata: {payload}\n\n"


def encode_comment(text: str) -> str:
    safe = text.replace("\n", " ").strip() or "keep-alive"
    return f": {safe}\n\n"
