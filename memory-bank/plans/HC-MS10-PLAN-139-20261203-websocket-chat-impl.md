---
stamp: HC-MS10-PLAN-139
sequence: 139
milestone: MS10
date: 2026-12-03
title: WebSocket Compliance Chat Implementation
status: implemented
phase: implementation
summary: >
  Staff open the compliance assistant on a JWT WebSocket. Tokens arrive
  as token_chunk events. An interrupt aborts that generation and the next
  reply is a new turn. Reconnect with the same session_id restores the
  transcript. API tests passed. The page was not clicked. The evaluation
  file stays unsaved until the human approves the chat result.
related_paths:
  - docs/Project_Contexts/healthcore-realtime-BRIEFING.md
  - services/knowledge_agent/chat_bridge.py
  - services/knowledge_agent/nodes.py
  - services/api/app/chat/
  - services/api/app/routers/agent.py
  - services/api/tests/test_agent_chat.py
  - uis/backoffice/app/(internal)/knowledge/page.tsx
  - uis/backoffice/lib/compliance-chat.ts
do_not_repeat:
  - Change the knowledge agent tools, prompts, or graph routes
  - Use LangGraph interrupt() as the stream abort
  - Mix Part 1 RFP or KPI event payloads into this socket
  - Edit data/pipelines/rag.py
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203.md
  - Overwrite memory-bank/evaluations/Results/RfpApproval-20261203.md
  - Save the Part 2 evaluation Results file before the human approves the chat result
  - Close MS10 from this stamp
  - Rewrite PLAN-135 through PLAN-138
  - Commit on the human's behalf
---

# HC-MS10-PLAN-139 — WebSocket Compliance Chat Implementation

## What shipped

- `POST /agent/chat/sessions` opens a `compliance_assistant` thread for the signed-in staff member.
- `WS /agent/chat/ws` requires the backoffice JWT in `?token=` or a first `auth` frame, and an existing `session_id` (`thread_id` must be that same id).
- The generate node streams only while a chat control is set. `POST /agent/query` still uses `deps.generate_answer`.
- Abort sets a flag, stops the token iterator, and marks the partial assistant message `interrupted`. `new_input` starts a new assistant message.
- Subscribers share `chat.<session_id>`. One turn calls the model once.
- `/knowledge` renders tokens as they arrive, can redirect mid-reply, and reconnects with backoff to the same `session_id`.

## Checks

- `pytest tests/test_agent_chat.py`: **8 passed**.
- `pytest tests/test_agent.py tests/test_agent_chat.py`: **20 passed**.
- `pytest tests/test_rfp_notifications.py tests/test_rfp.py tests/test_agent_chat.py`: **23 passed**.
- The backoffice `node_modules` folder is not installed, so eslint, `tsc`, and a click-through were not run.

## Agent instructions

1. Do not save the evaluation Results file until the human approves the chat result.
2. Do not overwrite `SseNotifications-20261203.md` or `RfpApproval-20261203.md`.
3. Do not close MS10 from this stamp.
4. Do not edit `data/pipelines/rag.py`.
5. The human commits.
