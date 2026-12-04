# SSE Notifications — WebSocket Chat (Part 2) — Evaluation

**Date:** 2026-12-03  
**Rubric:** MS10 Real-Time Systems, Part 2 — "What We Will Evaluate" (7 checks)  
**Implementation as of:** [HC-MS10-PLAN-139](../../plans/HC-MS10-PLAN-139-20261203-websocket-chat-impl.md)  
**Plan:** [HC-MS10-PLAN-138](../../plans/HC-MS10-PLAN-138-20261203-websocket-chat-plan.md)  
**Overall: 7/7 Pass.** This file does not close MS10.

| Doc | Path |
|-----|------|
| Challenge | [`docs/Project_Contexts/MS10-P2-WebSockets.md`](../../../docs/Project_Contexts/MS10-P2-WebSockets.md) |
| Company briefing | [`docs/Project_Contexts/healthcore-realtime-BRIEFING.md`](../../../docs/Project_Contexts/healthcore-realtime-BRIEFING.md) |
| Chat channel | [`services/api/app/chat/`](../../../services/api/app/chat/) |
| Token bridge | [`services/knowledge_agent/chat_bridge.py`](../../../services/knowledge_agent/chat_bridge.py) |
| API | [`services/api/app/routers/agent.py`](../../../services/api/app/routers/agent.py) |
| Backoffice | [`uis/backoffice/app/(internal)/knowledge/page.tsx`](../../../uis/backoffice/app/(internal)/knowledge/page.tsx) |
| Evidence tests | [`services/api/tests/test_agent_chat.py`](../../../services/api/tests/test_agent_chat.py) |

Saved after human approval on 2026-12-03. This file is the Part 2 result. It does not replace [SseNotifications-20261203.md](./SseNotifications-20261203.md) (Part 1, 6/6) or [RfpApproval-20261203.md](./RfpApproval-20261203.md).

## Method

- `POST /agent/chat/sessions` opens a `compliance_assistant` thread for the signed-in staff member. `thread_id` equals `session_id`.
- `WS /agent/chat/ws` uses the backoffice JWT in `?token=` or a first `auth` frame. A missing token or an unknown session closes with 1008 before `session_snapshot`.
- Named events: `token_chunk`, `user_message`, `interrupt_requested`, `generation_interrupted`, `generation_completed`, `session_snapshot`. Channel: `chat.<session_id>`.
- An interrupt stops the token iterator. The partial assistant message stays `interrupted`. The next input is a new assistant message.
- Reconnect with the same `session_id` returns `session_snapshot` before later tokens. The page waits 1s, 2s, 4s, 8s, 16s, then 30s.
- `pytest services/api/tests/test_agent_chat.py`: **8 passed**. With the agent tests: **20 passed**. With the RFP tests: **23 passed**.
- The backoffice page was not clicked. `node_modules` is not installed, so eslint and `tsc` were not run. A live network drop was not performed in the browser. The tests use a stand-in token stream. The API path streams the same prompt with `stream=True`.
- `.env` was not part of the evidence. The human commits.

## Rubric

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | The chat shows tokens as they are generated | Pass | `token_chunk` arrives before `generation_completed`. The page appends each token. |
| 2 | The socket requires the backoffice JWT; unauthenticated clients are rejected | Pass | Query token and first-frame auth. `test_socket_rejects_a_missing_token` closes with 1008. |
| 3 | The socket is bound to an existing conversation | Pass | `session_id` is required. `thread_id` is that same id. An unknown session is rejected. |
| 4 | Interrupt aborts the original generation | Pass | No further tokens for that `message_id`. Status stays `interrupted`. The next message contains the new input. |
| 5 | Reconnect restores the thread | Pass | The same `session_id` returns the interrupted reply and the later turn in `session_snapshot`. |
| 6 | One producer, many sockets, named events | Pass | `chat.<session_id>`. Two sockets received the same tokens from one model call. |
| 7 | Fields match the Part 2 briefing | Pass | `compliance_assistant`, session fields, and the named chat events. No RFP payloads. |

## Design answers

1. Part 1 is a one-way notice. This part needs the staff member to send a correction while tokens are still arriving, so the channel has to carry both directions.
2. The model runs once per turn. Every socket on `chat.<session_id>` gets a copy of that turn.
3. Abort is a flag on the token iterator. It is not a LangGraph pause. The partial message stays `interrupted`. The next input starts a new assistant message.

## Noted limits (accepted in this save)

1. The compliance page was not clicked. `uis/backoffice/node_modules` is not installed, so eslint and `tsc` were not run.
2. A live network drop was not performed in the browser. Reconnect evidence is the snapshot test and the backoff in the page.
3. The tests use a stand-in token stream. The running API streams the same prompt with `stream=True`.

## Agent instructions

1. Canonical Part 2 eval: this file. Official rubric score: **7/7 Pass**.
2. Do not overwrite [SseNotifications-20261203.md](./SseNotifications-20261203.md) or [RfpApproval-20261203.md](./RfpApproval-20261203.md).
3. Do not treat this as an MS10 milestone close.
4. Do not rewrite PLAN-135 through PLAN-139.
5. The human commits. Do not commit on their behalf. Do not commit `.env` files.
