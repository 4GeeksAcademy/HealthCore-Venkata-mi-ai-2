"""Coordinator knowledge agent — invokes the compiled LangGraph graph; no business logic here."""

from __future__ import annotations

import asyncio
import importlib
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, WebSocket, status
from starlette.websockets import WebSocketDisconnect
from pydantic import BaseModel, Field

from app.chat.bus import bus
from app.chat.service import accept_text, interrupt
from app.chat.store import store
from app.core.rate_limit import enforce_model_rate_limit
from app.core.security import decode_access_token
from app.deps.auth import get_current_user
from app.stores import auth_store

logger = logging.getLogger(__name__)
chat_logger = logging.getLogger("api.chat")

router = APIRouter(prefix="/agent", tags=["agent"])


def _agent_package() -> ModuleType:
    # Local runs: walk up to the monorepo root. In Compose /repo/services is on PYTHONPATH.
    for parent in Path(__file__).resolve().parents:
        if (parent / "services" / "knowledge_agent" / "__init__.py").is_file():
            for path in (parent, parent / "services"):
                if str(path) not in sys.path:
                    sys.path.insert(0, str(path))
            break
    return importlib.import_module("knowledge_agent")


def get_agent_runner() -> Any:
    return _agent_package().get_agent_runner()


class AgentQuery(BaseModel):
    question: str = Field(max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=64)


class AgentAnswer(BaseModel):
    answer: str
    outcome: str
    run_id: str
    sources: list[str]
    conversation_id: str
    memory_event: str


class GuardrailSummary(BaseModel):
    total: int
    by_failure_type: dict[str, int]
    by_action: dict[str, int]
    by_rule: dict[str, int]


@router.get("/guardrails/summary", response_model=GuardrailSummary)
def get_guardrail_summary(
    _user: dict = Depends(get_current_user),
    runner: Any = Depends(get_agent_runner),
) -> GuardrailSummary:
    """How many times each harness guardrail blocked or redirected in this session DB."""
    return GuardrailSummary(**runner.guardrail_summary())


@router.post("/query", response_model=AgentAnswer)
def post_agent_query(
    body: AgentQuery,
    _user: dict = Depends(get_current_user),
    runner: Any = Depends(get_agent_runner),
) -> AgentAnswer:
    enforce_model_rate_limit(_user)
    agent = _agent_package()
    access = importlib.import_module("knowledge_agent.tools.access")
    role_token = access.staff_tool_role.set(_user.get("role"))
    try:
        result = runner.run(
            body.question,
            conversation_id=body.conversation_id,
            actor_id=f"staff:{_user['id']}",
        )
    except agent.AgentRunFailed as exc:
        logger.error("Agent run %s failed at %s (%s)", exc.run_id, exc.node, exc.error_type)
        if exc.service_unavailable:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "The knowledge assistant is temporarily unavailable. Please try again. "
                    f"Reference: {exc.run_id}"
                ),
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"The knowledge assistant could not complete this request. Reference: {exc.run_id}",
        ) from exc
    finally:
        access.staff_tool_role.reset(role_token)
    if result.outcome == "invalid_question":
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=result.answer)
    return AgentAnswer(
        answer=result.answer,
        outcome=result.outcome,
        run_id=result.run_id,
        sources=list(result.sources),
        conversation_id=result.conversation_id,
        memory_event=result.memory_event,
    )


class ChatSessionBody(BaseModel):
    session_id: str
    thread_id: str
    agent_id: str
    user_id: str
    status: str
    created_at: str


def staff_from_token(token: str) -> dict | None:
    """Same JWT as the backoffice API. A bad token is refused before any chat event."""
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None
    user = auth_store.get_user_by_id(user_id)
    if user is None or not user.get("is_active", False):
        return None
    return user


@router.post("/chat/sessions", response_model=ChatSessionBody)
def post_chat_session(_user: dict = Depends(get_current_user)) -> ChatSessionBody:
    session = store.create(f"staff:{_user['id']}")
    body = store.public(session)
    body.pop("messages", None)
    return ChatSessionBody(**body)


def _bound_session_id(session_id: object, thread_id: object) -> str | None:
    left = session_id.strip() if isinstance(session_id, str) else ""
    right = thread_id.strip() if isinstance(thread_id, str) else ""
    if left and right and left != right:
        return None
    return left or right or None


async def _send_loop(websocket: WebSocket, subscriber) -> None:
    while True:
        record = await subscriber.queue.get()
        await websocket.send_json({"event": record["event"], "data": record["data"]})


@router.websocket("/chat/ws")
async def chat_ws(
    websocket: WebSocket,
    token: str | None = None,
    session_id: str | None = None,
    thread_id: str | None = None,
    runner: Any = Depends(get_agent_runner),
) -> None:
    await websocket.accept()
    try:
        staff = staff_from_token(token) if token else None
        bound = _bound_session_id(session_id, thread_id)
        if staff is None:
            try:
                first = await asyncio.wait_for(websocket.receive_json(), timeout=5)
            except (TimeoutError, WebSocketDisconnect, ValueError):
                await websocket.close(code=1008)
                return
            if not isinstance(first, dict) or first.get("event") != "auth":
                await websocket.close(code=1008)
                return
            data = first.get("data") if isinstance(first.get("data"), dict) else {}
            staff = staff_from_token(str(data.get("token") or ""))
            bound = bound or _bound_session_id(data.get("session_id"), data.get("thread_id"))
        if staff is None or not bound:
            await websocket.close(code=1008)
            return
        session = store.get(bound)
        if session is None or session.thread_id != bound:
            await websocket.close(code=1008)
            return
        subscriber = bus.subscribe(bound)
        await websocket.send_json({"event": "session_snapshot", "data": store.public(session)})
        sender = asyncio.create_task(_send_loop(websocket, subscriber))
        try:
            while True:
                raw = await websocket.receive_json()
                if not isinstance(raw, dict):
                    continue
                event = raw.get("event")
                data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
                stated = _bound_session_id(data.get("session_id"), data.get("thread_id"))
                if stated and stated != bound:
                    continue
                actor = f"staff:{staff['id']}"
                staff_role = str(staff.get("role") or "")
                if event == "user_message":
                    await accept_text(
                        bound,
                        str(data.get("text") or ""),
                        runner=runner,
                        actor_id=actor,
                        staff_role=staff_role,
                    )
                elif event == "interrupt_requested":
                    await interrupt(
                        bound,
                        str(data.get("new_input") or ""),
                        runner=runner,
                        actor_id=actor,
                        staff_role=staff_role,
                    )
        finally:
            sender.cancel()
            bus.unsubscribe(bound, subscriber)
            try:
                await sender
            except asyncio.CancelledError:
                pass
    except WebSocketDisconnect:
        return
    except Exception as exc:
        chat_logger.error("compliance chat socket failed (%s)", type(exc).__name__)
        try:
            await websocket.close(code=1011)
        except RuntimeError:
            return
