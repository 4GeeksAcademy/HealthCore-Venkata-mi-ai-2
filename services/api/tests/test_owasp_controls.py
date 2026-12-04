"""OWASP remediation checks: access, docs, headers, and the server baseline."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from app.stores import auth_store
from tests.conftest import STAFF_EMAIL, STAFF_PASSWORD

_REPO = Path(__file__).resolve().parents[3]
_HARDENING = _REPO / "deploy" / "hardening"


def _flower_guard():
    path = _REPO / "services" / "flower_guard.py"
    spec = importlib.util.spec_from_file_location("flower_guard", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_anonymous_operational_telemetry_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/telemetry/events",
        json={
            "events": [
                {
                    "eventId": "11111111-1111-4111-8111-111111111111",
                    "timestamp": "2026-09-25T18:00:00+00:00",
                    "sessionId": "sess-1",
                    "userId": None,
                    "event_type": "inbound_order_created",
                    "schemaVersion": "1.0.0",
                    "requestId": "req-1",
                    "properties": {"sku": "SKU-1", "quantity": 2},
                }
            ]
        },
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"


def test_anonymous_login_failure_telemetry_is_accepted(client: TestClient) -> None:
    response = client.post(
        "/telemetry/events",
        json={
            "events": [
                {
                    "eventId": "33333333-3333-4333-8333-333333333333",
                    "timestamp": "2026-09-25T18:00:00+00:00",
                    "sessionId": "sess-1",
                    "userId": None,
                    "event_type": "login_failed",
                    "schemaVersion": "1.0.0",
                    "requestId": "req-3",
                    "properties": {"reason": "invalid_credentials"},
                }
            ]
        },
    )
    assert response.status_code == 200
    assert response.json()["stored"] == 1


def test_telemetry_report_requires_a_staff_token(client: TestClient) -> None:
    response = client.get("/telemetry/report")
    assert response.status_code == 401


def test_interactive_docs_are_off(client: TestClient) -> None:
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_security_headers_on_health(client: TestClient) -> None:
    response = client.get("/health", headers={"x-forwarded-proto": "https"})
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["server"] == "healthcore"
    assert response.headers["strict-transport-security"].startswith("max-age=31536000")


def test_staff_cannot_list_or_read_other_users(
    client: TestClient, registered_user: dict, auth_headers: dict[str, str]
) -> None:
    other = client.post(
        "/users",
        json={"email": "qa.other@healthcore.example", "password": STAFF_PASSWORD, "name": "Other"},
    )
    assert other.status_code == 201
    other_id = other.json()["user"]["id"]

    listing = client.get("/users", headers=auth_headers)
    assert listing.status_code == 403

    foreign = client.get(f"/users/{other_id}", headers=auth_headers)
    assert foreign.status_code == 403

    own = client.get(f"/users/{registered_user['user']['id']}", headers=auth_headers)
    assert own.status_code == 200

    auth_store.update_user(registered_user["user"]["id"], role="admin")
    login = client.post("/auth/login", json={"email": STAFF_EMAIL, "password": STAFF_PASSWORD})
    admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    listing = client.get("/users", headers=admin_headers)
    assert listing.status_code == 200
    assert len(listing.json()) >= 2


def test_flower_refuses_to_start_without_basic_auth() -> None:
    guard = _flower_guard()
    try:
        guard.parse_basic_auth("")
    except ValueError as exc:
        assert "user:password" in str(exc)
    else:
        raise AssertionError("empty Flower auth was accepted")
    assert guard.parse_basic_auth("healthcore-ops:local-only") == "healthcore-ops:local-only"


def test_compose_binds_data_and_admin_ports_to_loopback() -> None:
    text = (_REPO / "docker-compose.yml").read_text(encoding="utf-8")
    for binding in (
        "127.0.0.1:6379:6379",
        "127.0.0.1:6333:6333",
        "127.0.0.1:5555:5555",
        "127.0.0.1:8001:8001",
        "127.0.0.1:3000:3000",
        "127.0.0.1:3001:3001",
    ):
        assert binding in text
    assert 'FLOWER_UNAUTHENTICATED_API: "true"' not in text
    assert 'FLOWER_UNAUTHENTICATED_API: "false"' in text
    assert "flower_guard.py" in text
    assert "USER healthcore" in (_REPO / "services" / "Dockerfile").read_text(encoding="utf-8")
    assert "USER healthcore" in (_REPO / "uis" / "Dockerfile").read_text(encoding="utf-8")


def test_ssh_root_login_is_disabled() -> None:
    text = (_HARDENING / "sshd-healthcore.conf").read_text(encoding="utf-8")
    assert "PermitRootLogin no" in text
    assert "PermitRootLogin yes" not in text
    assert "AllowUsers healthcore-ops" in text
    assert "PasswordAuthentication no" in text


def test_ops_user_is_not_root_and_folders_are_split() -> None:
    user = (_HARDENING / "create-ops-user.sh").read_text(encoding="utf-8")
    folders = (_HARDENING / "permissions.sh").read_text(encoding="utf-8")
    assert "useradd" in user
    assert "healthcore-ops" in user
    assert "UID 0" not in user or "not root" in user
    assert "/opt/healthcore/app" in folders and "0755" in folders
    assert "/var/log/healthcore" in folders and "0750" in folders
    assert "/etc/healthcore" in folders and "0640" in folders
    assert "root:healthcore-ops" in folders


def test_firewall_allows_only_the_edge_ports() -> None:
    text = (_HARDENING / "firewall.ufw.sh").read_text(encoding="utf-8")
    assert "ufw default deny incoming" in text
    assert "ufw allow 22/tcp" in text
    assert "ufw allow 80/tcp" in text
    assert "ufw allow 443/tcp" in text
    for closed in ("6379", "6333", "5555", "8001", "3000", "3001"):
        assert f"ufw deny {closed}/tcp" in text
    assert "ufw allow 6379" not in text
    assert "ufw allow 5555" not in text
