"""Build notification payloads from ticket and location numbers. No PHI fields."""

from __future__ import annotations

from typing import Any

from app.notifications.hub import hub

RFP_EVENT = "rfp_ticket_created"
KPI_EVENT = "kpi_threshold_alert"
DENIAL_THRESHOLD = 10.0
NO_SHOW_THRESHOLD = 25.0
_LOCATION_OK = set("abcdefghijklmnopqrstuvwxyz0123456789-")


class KpiRejected(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def rfp_ticket_payload(view: dict[str, Any]) -> dict[str, Any]:
    metadata = view.get("metadata") or {}
    return {
        "ticket_id": str(view.get("ticket_id") or ""),
        "rfp_id": view.get("rfp_id"),
        "client_name": str(metadata.get("client_name") or view.get("client_name") or ""),
        "client_country": str(metadata.get("client_country") or view.get("client_country") or ""),
        "program_type": str(metadata.get("program_type") or ""),
        "status": str(view.get("status") or ""),
        "created_at": str(view.get("created_at") or ""),
    }


def publish_rfp_ticket_created(view: dict[str, Any]) -> dict[str, Any] | None:
    if str(view.get("status") or "") != "analyzing":
        return None
    return hub.publish(RFP_EVENT, rfp_ticket_payload(view))


def _location_id(value: str) -> str:
    text = str(value or "").strip()
    if not text or len(text) > 32 or any(char not in _LOCATION_OK for char in text):
        raise KpiRejected("location_id")
    return text


def _rate(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise KpiRejected("rate")
    rate = float(value)
    if rate < 0 or rate > 100:
        raise KpiRejected("rate")
    return rate


def scan_kpi_thresholds(
    denial_rate_by_location: dict[str, Any] | None,
    no_show_rate_by_location: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    published: list[dict[str, Any]] = []
    checks = (
        ("denial_rate", denial_rate_by_location or {}, DENIAL_THRESHOLD),
        ("no_show_rate", no_show_rate_by_location or {}, NO_SHOW_THRESHOLD),
    )
    for kpi, rates, threshold in checks:
        if not isinstance(rates, dict):
            raise KpiRejected("rates")
        for raw_location, raw_rate in rates.items():
            location_id = _location_id(str(raw_location))
            value = _rate(raw_rate)
            if value <= threshold:
                hub.forget_kpi(location_id, kpi)
                continue
            if not hub.remember_kpi(location_id, kpi, value):
                continue
            published.append(
                hub.publish(
                    KPI_EVENT,
                    {
                        "location_id": location_id,
                        "kpi": kpi,
                        "value": value,
                        "threshold": threshold,
                    },
                )
            )
    return published
