"""One compliance-assistant turn, shared by every socket on that session."""

from __future__ import annotations

import asyncio
import importlib
import logging
import threading
from typing import Any

from app.chat.bus import bus
from app.chat.store import MAX_TEXT, store

logger = logging.getLogger(__name__)

UNAVAILABLE = (
    "The compliance assistant is temporarily unavailable. Please try again in a moment."
)


class _Turn:
    def __init__(self) -> None:
        self.abort = threading.Event()
        self.task: asyncio.Task | None = None
        self.assistant_id = ""


_turns: dict[str, _Turn] = {}
_locks: dict[str, asyncio.Lock] = {}


def reset() -> None:
    for turn in _turns.values():
        turn.abort.set()
    _turns.clear()
    _locks.clear()
    store.reset()
    bus.reset()


def _lock(session_id: str) -> asyncio.Lock:
    lock = _locks.get(session_id)
    if lock is None:
        lock = asyncio.Lock()
        _locks[session_id] = lock
    return lock


def _bridge():
    from app.routers.agent import _agent_package

    _agent_package()
    return importlib.import_module("knowledge_agent.chat_bridge")


def _phi_from_agent(text: str) -> bool:
    from app.routers.agent import _agent_package

    _agent_package()
    phi = importlib.import_module("knowledge_agent.memory.phi")
    return phi.phi_scan(text).hit


def _reject(session_id: str, reason: str) -> None:
    bus.publish(session_id, "chat_rejected", {"session_id": session_id, "reason": reason})


def _publish_user(session_id: str, message_id: str, text: str) -> None:
    bus.publish(
        session_id,
        "user_message",
        {"session_id": session_id, "message_id": message_id, "text": text},
    )


def _tokens(text: str) -> list[str]:
    if not text:
        return []
    parts = text.split(" ")
    return [part if index == len(parts) - 1 else part + " " for index, part in enumerate(parts) if part != ""]


async def accept_text(
    session_id: str,
    text: str,
    *,
    runner: Any,
    actor_id: str,
    staff_role: str | None = None,
) -> None:
    """Store the staff message and start one assistant turn. Abort a live turn first."""
    cleaned = (text or "").strip()
    if not cleaned:
        _reject(session_id, "empty")
        return
    if len(cleaned) > MAX_TEXT:
        _reject(session_id, "too_long")
        return
    if _phi_from_agent(cleaned):
        _reject(session_id, "not_allowed")
        return

    async with _lock(session_id):
        await _stop_locked(session_id)
        user = store.add_message(session_id, "user", cleaned, "complete")
        assistant = store.add_message(session_id, "assistant", "", "streaming")
        if user is None or assistant is None:
            return
        _publish_user(session_id, user.message_id, cleaned)
        turn = _Turn()
        turn.assistant_id = assistant.message_id
        turn.task = asyncio.create_task(
            _produce(
                session_id,
                assistant.message_id,
                cleaned,
                turn.abort,
                runner,
                actor_id,
                staff_role,
            )
        )
        _turns[session_id] = turn


async def interrupt(
    session_id: str,
    new_input: str,
    *,
    runner: Any,
    actor_id: str,
    staff_role: str | None = None,
) -> None:
    """Stop the live reply. A new input starts a new assistant message."""
    cleaned = (new_input or "").strip()
    if cleaned:
        await accept_text(
            session_id,
            cleaned,
            runner=runner,
            actor_id=actor_id,
            staff_role=staff_role,
        )
        return
    async with _lock(session_id):
        await _stop_locked(session_id)


async def _stop_locked(session_id: str) -> None:
    turn = _turns.get(session_id)
    if turn is None or turn.task is None or turn.task.done():
        return
    turn.abort.set()
    task = turn.task
    await task


def _emit_token(session_id: str, message_id: str, token: str, abort: threading.Event) -> None:
    if abort.is_set() or not token:
        return
    if _phi_from_agent(store.message_text(session_id, message_id) + token):
        return
    sequence = store.append_token(session_id, message_id, token)
    if sequence is None:
        return
    bus.publish(
        session_id,
        "token_chunk",
        {
            "session_id": session_id,
            "message_id": message_id,
            "token": token,
            "sequence": sequence,
        },
    )


def _finish_interrupted(session_id: str, message_id: str) -> None:
    message = store.mark(session_id, message_id, "interrupted")
    if message is None:
        return
    bus.publish(
        session_id,
        "generation_interrupted",
        {"session_id": session_id, "message_id": message_id, "status": "interrupted"},
    )


def _finish_completed(session_id: str, message_id: str) -> None:
    store.mark(session_id, message_id, "complete")
    bus.publish(
        session_id,
        "generation_completed",
        {"session_id": session_id, "message_id": message_id},
    )


def _run_agent(
    runner: Any,
    question: str,
    session_id: str,
    message_id: str,
    actor_id: str,
    abort: threading.Event,
    staff_role: str | None,
):
    bridge = _bridge()
    control = bridge.StreamControl(
        abort,
        lambda token: _emit_token(session_id, message_id, token, abort),
    )
    token = bridge.push_control(control)
    access = importlib.import_module("knowledge_agent.tools.access")
    role_token = access.staff_tool_role.set(staff_role)
    try:
        return runner.run(question, conversation_id=session_id, actor_id=actor_id)
    finally:
        access.staff_tool_role.reset(role_token)
        bridge.pop_control(token)


def _aborted(exc: BaseException, abort: threading.Event) -> bool:
    if abort.is_set():
        return True
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if current.__class__.__name__ == "GenerationAborted":
            return True
        current = current.__cause__ or current.__context__
    return False


async def _produce(
    session_id: str,
    message_id: str,
    question: str,
    abort: threading.Event,
    runner: Any,
    actor_id: str,
    staff_role: str | None,
) -> None:
    try:
        result = await asyncio.to_thread(
            _run_agent,
            runner,
            question,
            session_id,
            message_id,
            actor_id,
            abort,
            staff_role,
        )
    except Exception as exc:
        if _aborted(exc, abort):
            _finish_interrupted(session_id, message_id)
            return
        logger.error("compliance chat turn failed (%s)", type(exc).__name__)
        _emit_fallback(session_id, message_id, abort)
        return
    if abort.is_set():
        _finish_interrupted(session_id, message_id)
        return
    _emit_remainder(session_id, message_id, getattr(result, "answer", "") or "", abort)
    if abort.is_set():
        _finish_interrupted(session_id, message_id)
        return
    _finish_completed(session_id, message_id)


def _emit_remainder(session_id: str, message_id: str, final: str, abort: threading.Event) -> None:
    current = store.message_text(session_id, message_id)
    if not current:
        pending = final
    elif final.startswith(current):
        pending = final[len(current) :]
    elif current in final:
        pending = final.split(current, 1)[1]
    else:
        # The output guard replaced the reply. Keep the safe tokens already sent.
        return
    if _phi_from_agent(current + pending):
        return
    for token in _tokens(pending):
        if abort.is_set():
            return
        _emit_token(session_id, message_id, token, abort)


def _emit_fallback(session_id: str, message_id: str, abort: threading.Event) -> None:
    if store.message_text(session_id, message_id):
        _finish_completed(session_id, message_id)
        return
    for token in _tokens(UNAVAILABLE):
        if abort.is_set():
            _finish_interrupted(session_id, message_id)
            return
        _emit_token(session_id, message_id, token, abort)
    if abort.is_set():
        _finish_interrupted(session_id, message_id)
        return
    _finish_completed(session_id, message_id)
