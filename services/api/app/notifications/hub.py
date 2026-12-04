"""One queue per dashboard connection. Events stay in this API process."""

from __future__ import annotations

import asyncio
import os
import threading
from collections import deque
from typing import Any

from app.notifications.frames import encode_comment, encode_frame

_BUFFER = 200


def keepalive_seconds() -> float:
    raw = os.getenv("RFP_SSE_KEEPALIVE_SECONDS", "15").strip()
    try:
        return max(float(raw), 0.05)
    except ValueError:
        return 15.0


class _Subscriber:
    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()


class NotificationHub:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._next_id = 1
        self._events: deque[dict[str, Any]] = deque(maxlen=_BUFFER)
        self._subscribers: list[_Subscriber] = []
        self._kpi_sent: dict[tuple[str, str], float] = {}

    def reset(self) -> None:
        with self._lock:
            self._next_id = 1
            self._events.clear()
            self._subscribers.clear()
            self._kpi_sent.clear()

    def publish(self, event: str, data: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            record = {"id": self._next_id, "event": event, "data": dict(data)}
            self._next_id += 1
            self._events.append(record)
            subscribers = list(self._subscribers)
        for subscriber in subscribers:
            subscriber.loop.call_soon_threadsafe(subscriber.queue.put_nowait, record)
        return record

    def remember_kpi(self, location_id: str, kpi: str, value: float) -> bool:
        """Return True when this location and KPI should be published."""
        key = (location_id, kpi)
        with self._lock:
            previous = self._kpi_sent.get(key)
            if previous is not None and previous == value:
                return False
            self._kpi_sent[key] = value
            return True

    def forget_kpi(self, location_id: str, kpi: str) -> None:
        with self._lock:
            self._kpi_sent.pop((location_id, kpi), None)

    def replay_after(self, last_event_id: int) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(item) for item in self._events if int(item["id"]) > last_event_id]

    def subscribe(self) -> _Subscriber:
        subscriber = _Subscriber(asyncio.get_running_loop())
        with self._lock:
            self._subscribers.append(subscriber)
        return subscriber

    def unsubscribe(self, subscriber: _Subscriber) -> None:
        with self._lock:
            self._subscribers = [item for item in self._subscribers if item is not subscriber]


hub = NotificationHub()


def parse_last_event_id(raw: str | None) -> int:
    if raw is None or not str(raw).strip():
        return 0
    try:
        return max(int(str(raw).strip()), 0)
    except ValueError:
        return 0


async def iter_sse(last_event_id: int):
    subscriber = hub.subscribe()
    seen: set[int] = set()
    try:
        for record in hub.replay_after(last_event_id):
            seen.add(int(record["id"]))
            yield encode_frame(event_id=record["id"], event=record["event"], data=record["data"])
        if os.getenv("RFP_SSE_REPLAY_ONLY") == "1":
            return
        while True:
            try:
                record = await asyncio.wait_for(subscriber.queue.get(), timeout=keepalive_seconds())
            except TimeoutError:
                yield encode_comment("keep-alive")
                continue
            event_id = int(record["id"])
            if event_id in seen:
                continue
            seen.add(event_id)
            yield encode_frame(event_id=event_id, event=record["event"], data=record["data"])
    finally:
        hub.unsubscribe(subscriber)
