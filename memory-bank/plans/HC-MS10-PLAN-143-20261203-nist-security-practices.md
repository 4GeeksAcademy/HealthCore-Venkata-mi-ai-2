---
stamp: HC-MS10-PLAN-143
sequence: 143
milestone: MS10
date: 2026-12-03
title: NIST Security Practices for HealthCore AI
status: implemented
phase: implementation
summary: >
  NIST inventory and the urgent controls: per-staff rate limit on the two
  model routes, knowledge input check before the model, tool-text cleanup,
  and a human confirmation gate on desk memory and the RFP final document.
  Report is docs/security/nist-security-practices.md. Pytest for the NIST
  file plus knowledge, agent, guardrails, memory, and RFP approval was
  73 passed. The rubric is shown in chat and is not saved until the human
  approves. Does not close MS10. The human commits.
related_paths:
  - docs/security/nist-security-practices.md
  - services/api/app/core/rate_limit.py
  - services/api/app/routers/knowledge.py
  - services/api/app/routers/agent.py
  - services/knowledge_agent/guardrails/irreversible.py
  - services/knowledge_agent/guardrails/external.py
  - services/knowledge_agent/memory/turn.py
  - data/pipelines/rfp_approval/persist.py
  - services/api/tests/test_nist_controls.py
  - uis/backoffice/lib/user-facing-error.ts
do_not_repeat:
  - Overwrite memory-bank/evaluations/Results/OwaspTop10-20261203.md
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203.md
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203-websocket.md
  - Overwrite memory-bank/evaluations/Results/RfpApproval-20261203.md
  - Write memory-bank/evaluations/Results/NistSecurityPractices-20261203.md before the human approves the rubric
  - Treat this as an MS10 milestone close
  - Rewrite PLAN-135 through PLAN-142
  - Rate-limit the compliance chat socket
  - Change the PLAN-022 demo reset-link log
  - Commit on the human's behalf
  - Commit .env files
---

# HC-MS10-PLAN-143 — NIST Security Practices for HealthCore AI

## Decisions locked

- Report: [`docs/security/nist-security-practices.md`](../../docs/security/nist-security-practices.md).
- Regulatory text is HIPAA (US notice up to 60 days, BAA) and UK GDPR (ICO within 72 hours, DPA), from the cybersecurity briefing.
- Model routes `POST /agent/query` and `POST /knowledge/query` allow 30 calls per 60 seconds per staff user. Over the limit they return the wait sentence and do not call the model.
- A blocked knowledge question returns the canned refusal. A classifier or model failure returns the existing unavailable sentence.
- Desk memory and the RFP final document call `require_human_confirmation`. A missing yes does not write. A confirmed write still writes.
- The rubric stays in chat until the human approves it.

## Agent instructions

1. The human commits this work. Do not commit on their behalf.
2. Do not close MS10 from this stamp.
3. Do not rewrite PLAN-135 through PLAN-142.
4. Do not overwrite the SSE, WebSocket, RFP approval, or OWASP Results files from today.
5. Do not write `NistSecurityPractices-20261203.md` until the human approves the eight-item rubric.
6. Do not rate-limit `WS /agent/chat/ws`.
7. Do not change the PLAN-022 demo reset-link log.
8. Do not commit `.env` or `.env.example`.
