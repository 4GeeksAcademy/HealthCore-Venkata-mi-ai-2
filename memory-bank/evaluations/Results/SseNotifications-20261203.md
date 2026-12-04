# SSE Notifications (Part 1) — Evaluation

**Date:** 2026-12-03  
**Rubric:** MS10 Real-Time Systems, Part 1 — "What We Will Evaluate" (6 checks)  
**Implementation as of:** [HC-MS10-PLAN-136](../../plans/HC-MS10-PLAN-136-20261203-sse-notifications-impl.md)  
**Plan:** [HC-MS10-PLAN-135](../../plans/HC-MS10-PLAN-135-20261203-sse-notifications-plan.md)  
**Overall: 6/6 Pass.** This file does not close MS10.

| Doc | Path |
|-----|------|
| Challenge | [`docs/Project_Contexts/MS10-SSE_Notifications-part1.md`](../../../docs/Project_Contexts/MS10-SSE_Notifications-part1.md) |
| Company briefing | [`docs/Project_Contexts/healthcore-sse-BRIEFING.md`](../../../docs/Project_Contexts/healthcore-sse-BRIEFING.md) |
| Stream | [`services/api/app/notifications/`](../../../services/api/app/notifications/) |
| API | [`services/api/app/routers/rfp.py`](../../../services/api/app/routers/rfp.py) |
| Backoffice | [`uis/backoffice/app/(internal)/rfp/page.tsx`](../../../uis/backoffice/app/(internal)/rfp/page.tsx) |
| Optional alert | [`uis/backoffice/components/ops/OpsLiveAlerts.tsx`](../../../uis/backoffice/components/ops/OpsLiveAlerts.tsx) |
| Evidence tests | [`services/api/tests/test_rfp_notifications.py`](../../../services/api/tests/test_rfp_notifications.py) |

Saved after human approval on 2026-12-03. Same-day re-evals overwrite this file only.

## Method

- `GET /rfp/notifications/stream` on the existing API. The browser uses `fetch` and sends `Authorization: Bearer`. A missing token returns 401.
- `POST /rfp/tickets` publishes `rfp_ticket_created` after the ticket is stored with `status` `analyzing`. The JSON fields are `ticket_id`, `rfp_id`, `client_name`, `client_country`, `program_type`, `status`, and `created_at`.
- Optional event `kpi_threshold_alert` when a location denial rate is above 10 percent or a no-show rate is above 25 percent. The payload is `location_id`, `kpi`, `value`, and `threshold`.
- Each connection has its own queue. Reconnect waits 1s, 2s, 4s, 8s, 16s, then 30s, reloads the ticket list once, and sends `Last-Event-ID`. The screen ignores a `ticket_id` it already shows.
- `pytest services/api/tests/test_rfp_notifications.py services/api/tests/test_rfp.py`: **15 passed**.
- The backoffice page was not clicked. `node_modules` is not installed, so eslint and `tsc` were not run. A live network drop was not performed in the browser.
- `.env` was not part of the evidence. The human commits.

## Rubric

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | The screen shows a new proposal ticket with no refresh | Pass | The RFP page inserts `rfp_ticket_created` into the list and shows a separate notice. |
| 2 | A dropped connection reconnects, recovers missed tickets, and does not duplicate them | Pass | Backoff, one ticket-list reload, and `Last-Event-ID`. `test_last_event_id_replays_only_newer_frames`. |
| 3 | The stream requires the backoffice JWT, and the browser sends it with `fetch` | Pass | `test_stream_requires_the_backoffice_jwt` returns 401. The client does not use `EventSource`. |
| 4 | Named event, structured payload, and a wire test | Pass | `event: rfp_ticket_created`, `Content-Type` contains `text/event-stream`, and `data` is the ticket JSON. |
| 5 | No model or agent call | Pass | `test_notification_package_does_not_call_a_model`. |
| 6 | Fields match the company briefing | Pass | Status is `analyzing`. The optional event uses the 10 percent denial and 25 percent no-show cutoffs. |

## Design answers

1. Each open dashboard has its own queue. Fifty viewers mean fifty queues in this one API process.
2. Recovery is a ticket-list reload, then SSE with `Last-Event-ID`. The UI dedupes by `ticket_id` and by event id.
3. SSE is the one-way notice. A WebSocket belongs in Part 2, when someone must answer on the same connection.

## Noted limits (accepted in this save)

1. The RFP and operations screens were not clicked. `uis/backoffice/node_modules` is not installed, so eslint and `tsc` were not run.
2. A live network drop was not performed in the browser. The recovery evidence is the server replay test.
3. At registration, `rfp_id` and the client fields can still be empty. The event still carries `ticket_id` and `status` `analyzing`. It does not include the file name or the PDF.

## Agent instructions

1. Canonical eval: this file. Official rubric score: **6/6 Pass**.
2. Same-day re-evals overwrite this file only. Do not append a second `SseNotifications-20261203` file.
3. Do not treat this as an MS10 milestone close.
4. Do not rewrite PLAN-135 or PLAN-136.
5. The human commits. Do not commit on their behalf. Do not commit `.env` files.
