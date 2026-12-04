"""SSE frames for a new RFP ticket and a location threshold alert."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"


@pytest.fixture
def rfp_service(tmp_path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("RFP_DATABASE_URL", "sqlite:///" + (tmp_path / "rfp.db").as_posix())
    monkeypatch.setenv("RFP_RAW_DIR", str(tmp_path / "raw"))
    module = importlib.import_module("data.pipelines.rfp_intake.service")
    module.reset_engine()
    module.init_schema()
    yield module
    module.reset_engine()


def _frames(body: str) -> list[dict]:
    found = []
    for block in body.split("\n\n"):
        event = ""
        data = ""
        event_id = ""
        for line in block.split("\n"):
            if line.startswith("id: "):
                event_id = line[4:]
            elif line.startswith("event: "):
                event = line[7:]
            elif line.startswith("data: "):
                data = line[6:]
        if event and data:
            found.append({"id": event_id, "event": event, "data": json.loads(data)})
    return found


def _read_until(response, needle: str) -> str:
    body = ""
    for index, chunk in enumerate(response.iter_text()):
        body += chunk
        if needle in body or index >= 4:
            return body
    return body


def _upload(client: TestClient, auth_headers: dict, name: str) -> str:
    response = client.post(
        "/rfp/tickets",
        headers=auth_headers,
        files={"file": (name, PDF, "application/pdf")},
    )
    assert response.status_code == 202
    return response.json()["ticket_id"]


def test_stream_requires_the_backoffice_jwt(client: TestClient) -> None:
    response = client.get("/rfp/notifications/stream")
    assert response.status_code == 401


def test_stream_frames_a_named_rfp_ticket_event(
    client: TestClient, auth_headers: dict, rfp_service, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RFP_SSE_REPLAY_ONLY", "1")
    monkeypatch.setattr(rfp_service, "enqueue", lambda ticket_id: None)
    ticket_id = _upload(client, auth_headers, "healthcore-request-1.pdf")
    with client.stream("GET", "/rfp/notifications/stream", headers=auth_headers) as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        assert response.headers["cache-control"] == "no-cache"
        body = _read_until(response, "rfp_ticket_created")
    frames = _frames(body)
    assert frames[0]["event"] == "rfp_ticket_created"
    payload = frames[0]["data"]
    assert payload["ticket_id"] == ticket_id
    assert payload["status"] == "analyzing"
    assert set(payload) == {
        "ticket_id",
        "rfp_id",
        "client_name",
        "client_country",
        "program_type",
        "status",
        "created_at",
    }
    assert "patient" not in body.lower()


def test_last_event_id_replays_only_newer_frames(
    client: TestClient, auth_headers: dict, rfp_service, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RFP_SSE_REPLAY_ONLY", "1")
    monkeypatch.setattr(rfp_service, "enqueue", lambda ticket_id: None)
    first = _upload(client, auth_headers, "healthcore-request-1.pdf")
    second = _upload(client, auth_headers, "healthcore-request-2.pdf")
    with client.stream("GET", "/rfp/notifications/stream", headers=auth_headers) as response:
        body = _read_until(response, second)
    frames = _frames(body)
    first_frame = next(item for item in frames if item["data"]["ticket_id"] == first)
    with client.stream(
        "GET",
        "/rfp/notifications/stream",
        headers={**auth_headers, "Last-Event-ID": first_frame["id"]},
    ) as response:
        replay = _read_until(response, second)
    replayed = _frames(replay)
    assert [item["data"]["ticket_id"] for item in replayed] == [second]


def test_kpi_threshold_uses_the_briefing_cutoffs(
    client: TestClient, auth_headers: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RFP_SSE_REPLAY_ONLY", "1")
    denied = client.post("/rfp/notifications/kpi-scan", json={"denial_rate_by_location": {"us-tx-001": 50}})
    assert denied.status_code == 401
    first = client.post(
        "/rfp/notifications/kpi-scan",
        headers=auth_headers,
        json={
            "denial_rate_by_location": {"us-tx-001": 50, "us-ga-001": 10},
            "no_show_rate_by_location": {"us-fl-001": 25},
        },
    )
    assert first.status_code == 200
    alerts = first.json()["alerts"]
    assert alerts == [
        {"location_id": "us-tx-001", "kpi": "denial_rate", "value": 50.0, "threshold": 10.0}
    ]
    again = client.post(
        "/rfp/notifications/kpi-scan",
        headers=auth_headers,
        json={"denial_rate_by_location": {"us-tx-001": 50}},
    )
    assert again.json()["alerts"] == []
    rejected = client.post(
        "/rfp/notifications/kpi-scan",
        headers=auth_headers,
        json={"denial_rate_by_location": {"Patient Name": 50}},
    )
    assert rejected.status_code == 400
    with client.stream("GET", "/rfp/notifications/stream", headers=auth_headers) as response:
        body = _read_until(response, "kpi_threshold_alert")
    frames = _frames(body)
    assert frames[0]["event"] == "kpi_threshold_alert"
    assert "patient" not in json.dumps(frames[0]["data"]).lower()


@pytest.mark.anyio
async def test_idle_stream_sends_a_keepalive_comment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RFP_SSE_KEEPALIVE_SECONDS", "0.05")
    monkeypatch.delenv("RFP_SSE_REPLAY_ONLY", raising=False)
    from app.notifications.hub import hub, iter_sse

    hub.reset()
    generator = iter_sse(0)
    frame = await generator.__anext__()
    assert frame == ": keep-alive\n\n"
    await generator.aclose()


def test_notification_package_does_not_call_a_model() -> None:
    folder = Path(__file__).resolve().parents[1] / "app" / "notifications"
    text = "\n".join(path.read_text(encoding="utf-8") for path in folder.glob("*.py")).lower()
    for banned in ("openai", "langgraph", "langchain", "chatopenai"):
        assert banned not in text
