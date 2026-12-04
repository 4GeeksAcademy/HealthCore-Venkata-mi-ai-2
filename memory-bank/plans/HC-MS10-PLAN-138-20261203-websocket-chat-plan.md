---
stamp: HC-MS10-PLAN-138
sequence: 138
milestone: MS10
date: 2026-12-03
title: WebSocket Compliance Chat Plan
status: planned
phase: planning
summary: >
  Part 2 plan for the compliance assistant. Staff get token-by-token
  replies on a JWT WebSocket bound to session_id. An interrupt aborts
  that generation. Reconnect restores the same thread. The evaluation
  file stays unsaved until the human approves the chat result.
related_paths:
  - docs/Project_Contexts/MS10-P2-WebSockets.md
  - docs/Project_Contexts/healthcore-realtime-BRIEFING.md
  - services/knowledge_agent/chat_bridge.py
  - services/api/app/chat/
  - services/api/app/routers/agent.py
  - services/api/tests/test_agent_chat.py
  - uis/backoffice/app/(internal)/knowledge/page.tsx
do_not_repeat:
  - Change the knowledge agent tools, prompts, or graph routes
  - Use LangGraph interrupt() as the stream abort
  - Mix Part 1 RFP or KPI event payloads into this socket
  - Edit data/pipelines/rag.py
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203.md
  - Overwrite memory-bank/evaluations/Results/RfpApproval-20261203.md
  - Save the Part 2 evaluation Results file before the human approves the chat result
  - Close MS10 from this stamp
  - Rewrite PLAN-135, PLAN-136, or PLAN-137
  - Commit on the human's behalf
---

# HC-MS10-PLAN-138 — WebSocket Compliance Chat Plan

## Challenge

The compliance assistant already answers Claire Whitfield's staff on `POST /agent/query`. The reply arrives in one piece. Part 2 keeps that agent and changes the channel: tokens while the model is producing them, a way to stop that reply, and the same conversation after the socket drops.

SSE cannot do this. The client has to send `user_message` and `interrupt_requested` while `token_chunk` events are still arriving.

## Decisions locked

- Extend `POST /agent/query`'s agent. Socket: `WS /agent/chat/ws`. Create the thread with `POST /agent/chat/sessions`. The page stays `/knowledge` in the backoffice.
- Chat session fields: `session_id`, `agent_id` `compliance_assistant`, `user_id` `staff:{id}`, `status` `active` | `interrupted` | `closed`, `created_at`. `thread_id` equals `session_id`.
- JWT is the backoffice token. `?token=` or a first `auth` frame. A missing or unknown session closes the socket before `session_snapshot`.
- Events: `token_chunk`, `user_message`, `interrupt_requested`, `generation_interrupted`, `generation_completed`, `session_snapshot`. `chat_rejected` is only for an empty, too long, or disallowed staff message, and it does not copy that text.
- One channel per session, `chat.<session_id>`. One generation task. Each socket has its own queue. A second viewer does not call the model again.
- The generate node calls `answer_text`. With no chat control, that is still `deps.generate_answer`. A chat turn sets a thread-local control, streams tokens, and raises `GenerationAborted` when the abort flag is set. LangGraph `interrupt()` is not used.
- The partial assistant message stays, with `status` `interrupted`. The next staff text is a new user message and a new assistant message.
- Reconnect sends the same `session_id`. The server sends `session_snapshot` before later tokens. The browser waits 1s, 2s, 4s, 8s, 16s, then 30s.
- No patient identifier in a payload. Each token is scanned before it is published.

## Design answers

1. Part 1 is a one-way notice. This part needs the staff member to send a correction while tokens are still arriving, so the channel has to carry both directions.
2. The model runs once per turn. `chat.<session_id>` fans that turn out to every socket subscribed to the session.
3. Abort is a flag on the token iterator. It is not a graph pause. The partial message remains `interrupted`. The next input starts a new assistant turn.

## Tests the implementation must pass

- A socket with no JWT closes before any chat event.
- A known session sends `session_snapshot` with `thread_id` equal to `session_id`.
- `token_chunk` events arrive before `generation_completed`.
- An interrupt emits no further tokens for that message, keeps it `interrupted`, and the next reply is a new message that reflects `new_input`.
- Reconnect with the same `session_id` returns the saved messages.
- Two sockets on one session share one model call.

## Agent instructions

1. Implement this plan on the existing agent and the `/knowledge` page.
2. Do not edit `data/pipelines/rag.py`.
3. Do not save the evaluation Results file until the human approves the chat result.
4. Do not overwrite today's SSE or RFP approval Results files.
5. Do not close MS10 from the implementation stamp.
6. The human commits. Do not commit `.env` files.
