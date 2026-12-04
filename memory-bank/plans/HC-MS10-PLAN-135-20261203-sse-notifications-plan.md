---
stamp: HC-MS10-PLAN-135
sequence: 135
milestone: MS10
date: 2026-12-03
title: SSE Notifications Plan
status: planned
phase: planning
summary: >
  Part 1 plan for real-time RFP ticket notices on the existing backoffice.
  A JWT-protected SSE stream emits rfp_ticket_created when a ticket is
  registered as analyzing. The optional HealthCore case emits
  kpi_threshold_alert when a location denial rate exceeds 10 percent or a
  no-show rate exceeds 25 percent. The evaluation file stays unsaved until
  the human approves the chat result.
related_paths:
  - docs/Project_Contexts/MS10-SSE_Notifications-part1.md
  - docs/Project_Contexts/healthcore-sse-BRIEFING.md
  - services/api/app/notifications/
  - services/api/app/routers/rfp.py
  - services/api/tests/test_rfp_notifications.py
  - uis/backoffice/app/(internal)/rfp/page.tsx
  - uis/backoffice/app/(internal)/ops/page.tsx
do_not_repeat:
  - Edit docs/Project_Contexts/healthcore-rfp-BRIEFING.md
  - Call a model or agent from this notification path
  - Use EventSource as the browser client
  - Put a patient name, diagnosis, or member id in an SSE payload
  - Use the older 8 percent denial or 20 percent no-show flags for kpi_threshold_alert
  - Create a separate delivery app or folder
  - Save the Part 1 evaluation Results file before the human approves the chat result
  - Close MS10 from this stamp
  - Rewrite PLAN-131 through PLAN-134
---

# HC-MS10-PLAN-135 — SSE Notifications Plan

## Challenge

Revenue Cycle finds a new proposal only by opening the RFP screen. This part pushes that notice when a ticket is registered. It is a communication layer. Part 2 chat is out of scope.

The optional extension in this plan is the briefing's business-metric alert, not agent escalation. Escalation would risk clinical text. The metric alert uses a location id, a KPI name, and a number.

## Decisions locked

- One stream: `GET /rfp/notifications/stream`. Same JWT as the rest of the backoffice (`Authorization: Bearer`). No token returns 401.
- Named event `rfp_ticket_created`. JSON `data` uses existing ticket fields: `ticket_id`, `rfp_id`, `client_name`, `client_country`, `program_type`, `status`, `created_at`. It fires from `POST /rfp/tickets` after the row is stored with `status` `analyzing`. It does not fire again on reprocess.
- At registration, `rfp_id` and the client fields may be empty. The event still names the ticket and the initial status. The payload does not include the file name or the PDF.
- Named event `kpi_threshold_alert`. Payload: `location_id`, `kpi` (`denial_rate` or `no_show_rate`), `value`, `threshold`. Thresholds are the briefing values: denial rate above 10, no-show rate above 25. `POST /rfp/notifications/kpi-scan` checks those numbers and publishes only the breaches. The same location and KPI are not published again while the value is unchanged.
- Headers: `Content-Type: text/event-stream`, `Cache-Control: no-cache`, `Connection: keep-alive`, `X-Accel-Buffering: no`. A `: keep-alive` comment is sent when the stream is idle.
- Each open dashboard has its own subscriber queue. Publishing fans out inside this API process. Fifty viewers means fifty queues, not one shared browser connection. A second API process would not see these events. This app runs as one API process.
- Recovery is refetch-then-SSE for tickets, plus `Last-Event-ID` replay from a 200-event memory buffer for both event names. The screen dedupes tickets by `ticket_id` and alerts by event id.
- The browser uses `fetch` and `ReadableStream`. Backoff starts at 1 second and doubles up to 30 seconds. A 401 stops the loop and asks the person to sign in. After a drop, the RFP screen reloads the ticket list once, then continues the stream.
- The existing 3-second status poll stays for tickets already on screen, because this stream announces registration and threshold breaches, not later status changes. A new ticket is inserted from the event without a list refetch on that event.
- SSE is one-way. A WebSocket belongs in Part 2, when someone must answer on the same channel.
- No model or agent import in this path.

## Design answers

1. Each connection is independent. The server keeps a queue per connection and copies each event into those queues. Fifty people cost fifty queues in this process. They do not share a socket.
2. Recovery is refetch of `GET /rfp/tickets` on reconnect, then SSE with `Last-Event-ID`. The list is the source of truth for tickets. Replay covers events still in the buffer, including KPI alerts. The UI ignores a `ticket_id` or event id it already shows.
3. SSE fits a server-to-screen notice. It stops being the right tool when the screen must send a decision back on that same connection.

## Tests the implementation must pass

- `GET /rfp/notifications/stream` without a JWT is 401.
- With a JWT, the response content type contains `text/event-stream`, the frame uses `event: rfp_ticket_created`, and `data` is JSON with `ticket_id` and `status` `analyzing`.
- `Last-Event-ID` returns only newer frames.
- A denial rate of 50 publishes `kpi_threshold_alert`. A rate of 10 does not. The payload has no patient field.
- The notification package source does not import a model client.

## Agent instructions

1. Implement this plan under the existing API and backoffice. Do not open a new app.
2. Do not edit `docs/Project_Contexts/healthcore-rfp-BRIEFING.md`.
3. Do not save the evaluation Results file until the human approves the chat result.
4. Do not close MS10 from the implementation stamp.
5. The human commits. Do not commit `.env` files.
