---
stamp: HC-MS10-PLAN-136
sequence: 136
milestone: MS10
date: 2026-12-03
title: SSE Notifications Implementation
status: implemented
phase: implementation
summary: >
  The backoffice RFP screen receives rfp_ticket_created over a JWT SSE
  stream when a ticket is registered as analyzing. The optional alert
  kpi_threshold_alert fires when a location denial rate is above 10 percent
  or a no-show rate is above 25 percent. API tests passed. The screen was
  not clicked. The evaluation file stays unsaved until the human approves
  the chat result.
related_paths:
  - docs/Project_Contexts/healthcore-sse-BRIEFING.md
  - services/api/app/notifications/
  - services/api/app/routers/rfp.py
  - services/api/tests/test_rfp_notifications.py
  - uis/backoffice/app/(internal)/rfp/page.tsx
  - uis/backoffice/components/ops/OpsLiveAlerts.tsx
do_not_repeat:
  - Edit docs/Project_Contexts/healthcore-rfp-BRIEFING.md
  - Call a model or agent from this notification path
  - Use EventSource as the browser client
  - Set RFP_SSE_REPLAY_ONLY outside tests
  - Put a patient name, diagnosis, or member id in an SSE payload
  - Use the older 8 percent denial or 20 percent no-show flags for kpi_threshold_alert
  - Save the Part 1 evaluation Results file before the human approves the chat result
  - Close MS10 from this stamp
  - Rewrite PLAN-135
---

# HC-MS10-PLAN-136 — SSE Notifications Implementation

## What shipped

- `GET /rfp/notifications/stream` requires the backoffice JWT and sends `text/event-stream` frames with `id`, `event`, and JSON `data`. Idle streams send `: keep-alive`.
- `POST /rfp/tickets` publishes `rfp_ticket_created` after the ticket is stored as `analyzing`.
- `POST /rfp/notifications/kpi-scan` publishes `kpi_threshold_alert` only above the briefing cutoffs.
- The RFP page inserts a new ticket from the event and shows a separate notice. The operations page scans location rates and shows threshold alerts.
- Reconnect waits 1s, 2s, 4s, 8s, 16s, then 30s, reloads the ticket list once, and sends `Last-Event-ID`.

## Checks

- `pytest services/api/tests/test_rfp_notifications.py services/api/tests/test_rfp.py`: **15 passed**.
- The backoffice `node_modules` folder is not installed, so eslint, `tsc`, and a click-through were not run.

## Agent instructions

1. Do not save the evaluation Results file until the human approves the chat result.
2. Do not close MS10 from this stamp.
3. Do not edit `docs/Project_Contexts/healthcore-rfp-BRIEFING.md`.
4. Do not set `RFP_SSE_REPLAY_ONLY` in a running API. That flag closes the stream after buffered frames so tests can finish.
5. The human commits.
