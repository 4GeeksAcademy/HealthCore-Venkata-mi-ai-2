"""WebSocket contract for the compliance assistant. No RFP notification payloads."""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest
from app.chat.bus import bus, channel_name
from app.main import app
from app.routers import agent as agent_router
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

CHUNK = {
    "source_document": "compliance-policy",
    "chunk_index": 1,
    "section": "UK GDPR",
    "text": "UK GDPR applies to the London and Manchester clinics.",
    "score": 0.8,
}


class StubRag:
    def retrieve(self, question: str) -> list[dict[str, Any]]:
        return [CHUNK]

    def generate_answer(self, question: str, context: list[dict[str, Any]]) -> str:
        return "unused"


@pytest.fixture
def use_stub(tmp_path: Path):
    agent_router._agent_package()
    agent = importlib.import_module("knowledge_agent")
    runners = []

    def _use():
        runner = agent.AgentRunner(
            deps=agent.AgentDependencies(
                retrieve=StubRag().retrieve,
                generate_answer=StubRag().generate_answer,
                plan_sources=agent.rules_plan,
            ),
            state_dir=tmp_path,
        )
        runners.append(runner)
        app.dependency_overrides[agent_router.get_agent_runner] = lambda: runner
        return runner

    yield _use
    app.dependency_overrides.pop(agent_router.get_agent_runner, None)
    for runner in runners:
        runner.close()


def _token(auth_headers: dict) -> str:
    return auth_headers["Authorization"].removeprefix("Bearer ")


def _open_session(client: TestClient, auth_headers: dict) -> str:
    response = client.post("/agent/chat/sessions", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["agent_id"] == "compliance_assistant"
    assert body["status"] == "active"
    assert body["thread_id"] == body["session_id"]
    assert body["user_id"].startswith("staff:")
    assert body["created_at"]
    return body["session_id"]


def _url(session_id: str, token: str) -> str:
    return f"/agent/chat/ws?token={quote(token)}&session_id={quote(session_id)}"


def _patch_tokens(monkeypatch: pytest.MonkeyPatch, iterator):
    agent_router._agent_package()
    bridge = importlib.import_module("knowledge_agent.chat_bridge")
    monkeypatch.setattr(bridge, "iterate_model_tokens", iterator)


def test_channel_name_is_one_per_session() -> None:
    assert channel_name("chat_0076") == "chat.chat_0076"


def test_two_subscribers_receive_one_publish() -> None:
    import asyncio

    async def _listen():
        first = bus.subscribe("chat_fan")
        second = bus.subscribe("chat_fan")
        bus.publish("chat_fan", "token_chunk", {"session_id": "chat_fan", "token": "Under", "sequence": 1})
        left = await first.queue.get()
        right = await second.queue.get()
        bus.unsubscribe("chat_fan", first)
        bus.unsubscribe("chat_fan", second)
        return left, right

    left, right = asyncio.run(_listen())
    assert left["channel"] == "chat.chat_fan"
    assert left["data"] == right["data"]
    assert left["event"] == "token_chunk"


def test_socket_rejects_a_missing_token(client: TestClient) -> None:
    with pytest.raises(WebSocketDisconnect) as caught:
        with client.websocket_connect("/agent/chat/ws?session_id=chat_missing") as ws:
            ws.send_json({"event": "user_message", "data": {"session_id": "chat_missing", "text": "Hello"}})
            ws.receive_json()
    assert caught.value.code == 1008


def test_socket_rejects_an_unknown_session(client: TestClient, auth_headers: dict) -> None:
    url = f"/agent/chat/ws?token={quote(_token(auth_headers))}&session_id=chat_missing"
    with pytest.raises(WebSocketDisconnect) as caught:
        with client.websocket_connect(url) as ws:
            ws.receive_json()
    assert caught.value.code == 1008


def test_first_frame_auth_then_snapshot(client: TestClient, auth_headers: dict) -> None:
    session_id = _open_session(client, auth_headers)
    url = f"/agent/chat/ws?session_id={quote(session_id)}"
    with client.websocket_connect(url) as ws:
        ws.send_json({"event": "auth", "data": {"token": _token(auth_headers)}})
        snapshot = ws.receive_json()
    assert snapshot["event"] == "session_snapshot"
    assert snapshot["data"]["session_id"] == session_id
    assert snapshot["data"]["thread_id"] == session_id
    assert snapshot["data"]["messages"] == []


def test_tokens_stream_before_the_reply_is_marked_complete(
    client: TestClient, auth_headers: dict, use_stub, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def fake(question: str, context: list, abort) -> Any:
        calls.append(question)
        yield "There is no fee. "
        yield "Source: cancellation-policy"

    _patch_tokens(monkeypatch, fake)
    use_stub()
    session_id = _open_session(client, auth_headers)
    with client.websocket_connect(_url(session_id, _token(auth_headers))) as ws:
        assert ws.receive_json()["event"] == "session_snapshot"
        ws.send_json(
            {
                "event": "user_message",
                "data": {"session_id": session_id, "text": "What is the cancellation policy?"},
            }
        )
        events = []
        for _ in range(12):
            events.append(ws.receive_json())
            if events[-1]["event"] == "generation_completed":
                break
    names = [item["event"] for item in events]
    assert names[0] == "user_message"
    assert "token_chunk" in names
    assert names.index("token_chunk") < names.index("generation_completed")
    chunks = [item for item in events if item["event"] == "token_chunk"]
    assert len(chunks) >= 2
    assert chunks[0]["data"]["token"] == "There is no fee. "
    assert chunks[0]["data"]["sequence"] == 1
    assert chunks[0]["data"]["session_id"] == session_id
    assert calls == ["What is the cancellation policy?"]
    assert "rfp_ticket_created" not in names
    assert "kpi_threshold_alert" not in names


def test_interrupt_stops_the_first_reply_and_starts_a_new_turn(
    client: TestClient, auth_headers: dict, use_stub, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def fake(question: str, context: list, abort) -> Any:
        calls.append(question)
        if "UK GDPR" in question:
            yield "UK GDPR applies to staff records. "
            yield "Source: compliance-policy"
            return
        yield "HIPAA "
        if abort.wait(2):
            return
        yield "would continue "

    _patch_tokens(monkeypatch, fake)
    use_stub()
    session_id = _open_session(client, auth_headers)
    token = _token(auth_headers)
    with client.websocket_connect(_url(session_id, token)) as ws:
        assert ws.receive_json()["event"] == "session_snapshot"
        ws.send_json(
            {
                "event": "user_message",
                "data": {"session_id": session_id, "text": "What should staff follow under HIPAA?"},
            }
        )
        first_id = ""
        while True:
            event = ws.receive_json()
            if event["event"] == "token_chunk":
                first_id = event["data"]["message_id"]
                assert event["data"]["token"] == "HIPAA "
                break
        ws.send_json(
            {
                "event": "interrupt_requested",
                "data": {
                    "session_id": session_id,
                    "new_input": "wait, my question was about UK GDPR, not HIPAA",
                },
            }
        )
        later = []
        for _ in range(16):
            later.append(ws.receive_json())
            if later[-1]["event"] == "generation_completed":
                break
    interrupted = [item for item in later if item["event"] == "generation_interrupted"]
    assert len(interrupted) == 1
    assert interrupted[0]["data"]["message_id"] == first_id
    assert interrupted[0]["data"]["status"] == "interrupted"
    assert interrupted[0]["data"]["session_id"] == session_id
    after = later[later.index(interrupted[0]) + 1 :]
    assert all(
        item["event"] != "token_chunk" or item["data"]["message_id"] != first_id for item in after
    )
    assert all(item["data"].get("token") != "would continue " for item in later if item["event"] == "token_chunk")
    completed = [item for item in later if item["event"] == "generation_completed"]
    assert len(completed) == 1
    assert completed[0]["data"]["message_id"] != first_id
    reply = "".join(
        item["data"]["token"]
        for item in later
        if item["event"] == "token_chunk" and item["data"]["message_id"] == completed[0]["data"]["message_id"]
    )
    assert "UK GDPR" in reply
    assert calls[0] == "What should staff follow under HIPAA?"
    assert "UK GDPR" in calls[1]
    assert len(calls) == 2

    with client.websocket_connect(_url(session_id, token)) as again:
        snapshot = again.receive_json()
    assert snapshot["event"] == "session_snapshot"
    assert snapshot["data"]["session_id"] == session_id
    assert snapshot["data"]["thread_id"] == session_id
    messages = snapshot["data"]["messages"]
    assert len(messages) >= 3
    partial = next(item for item in messages if item["message_id"] == first_id)
    assert partial["status"] == "interrupted"
    assert partial["text"].startswith("HIPAA")
    assert "would continue" not in partial["text"]
    fresh = next(item for item in messages if item["message_id"] == completed[0]["data"]["message_id"])
    assert fresh["message_id"] != partial["message_id"]
    assert "UK GDPR" in fresh["text"]


def test_second_socket_sees_the_same_turn_without_a_second_model_call(
    client: TestClient, auth_headers: dict, use_stub, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def fake(question: str, context: list, abort) -> Any:
        calls.append(question)
        yield "Shared "
        yield "reply"

    _patch_tokens(monkeypatch, fake)
    use_stub()
    session_id = _open_session(client, auth_headers)
    url = _url(session_id, _token(auth_headers))
    with client.websocket_connect(url) as first, client.websocket_connect(url) as second:
        assert first.receive_json()["event"] == "session_snapshot"
        assert second.receive_json()["event"] == "session_snapshot"
        assert bus.subscriber_count(session_id) == 2
        first.send_json(
            {"event": "user_message", "data": {"session_id": session_id, "text": "What is the cancellation policy?"}}
        )
        seen = []
        for _ in range(10):
            seen.append(first.receive_json())
            if seen[-1]["event"] == "generation_completed":
                break
        other = []
        for _ in range(10):
            other.append(second.receive_json())
            if other[-1]["event"] == "generation_completed":
                break
    assert len(calls) == 1
    assert [item["data"]["token"] for item in seen if item["event"] == "token_chunk"] == [
        item["data"]["token"] for item in other if item["event"] == "token_chunk"
    ]
