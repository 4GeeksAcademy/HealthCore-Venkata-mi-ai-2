"""One in-process channel per compliance chat session.

The agent publishes once. Every open socket for that session has its own queue.
A second API process would not see these events. This API runs as one process.
"""

from __future__ import annotations

import asyncio
import threading
from typing import Any


def channel_name(session_id: str) -> str:
    return f"chat.{session_id}"


class Subscriber:
    def __init__(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop
        self.queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()


class ChatBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[Subscriber]] = {}

    def reset(self) -> None:
        with self._lock:
            self._subscribers.clear()

    def subscribe(self, session_id: str) -> Subscriber:
        subscriber = Subscriber(asyncio.get_running_loop())
        with self._lock:
            self._subscribers.setdefault(session_id, []).append(subscriber)
        return subscriber

    def unsubscribe(self, session_id: str, subscriber: Subscriber) -> None:
        with self._lock:
            current = self._subscribers.get(session_id, [])
            self._subscribers[session_id] = [item for item in current if item is not subscriber]

    def subscriber_count(self, session_id: str) -> int:
        with self._lock:
            return len(self._subscribers.get(session_id, []))

    def publish(self, session_id: str, event: str, data: dict[str, Any]) -> None:
        record = {"event": event, "data": dict(data), "channel": channel_name(session_id)}
        with self._lock:
            subscribers = list(self._subscribers.get(session_id, []))
        for subscriber in subscribers:
            subscriber.loop.call_soon_threadsafe(subscriber.queue.put_nowait, record)


bus = ChatBus()
