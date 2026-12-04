---
stamp: HC-MS10-PLAN-141
sequence: 141
milestone: MS10
date: 2026-12-03
title: OWASP Top 10 Audit and Critical Remediation
status: implemented
phase: implementation
summary: >
  Server baseline forbids root SSH, adds healthcore-ops, splits code logs
  and secrets, and allows only ports 22, 80, and 443. Critical fixes close
  open telemetry reads, staff-directory reads, desk-role agent tools, and
  the unauthenticated Flower and public data ports. The audit is
  docs/security/owasp-top10-audit.md. The rubric file stays unsaved until
  the human approves it. Does not close MS10.
related_paths:
  - docs/Project_Contexts/MS10-owasp-top10-audit.md
  - docs/Project_Contexts/healthcore-cyber-BRIEFING.md
  - docs/security/owasp-top10-audit.md
  - deploy/hardening
  - docker-compose.yml
  - services/Dockerfile
  - services/flower_guard.py
  - services/api/app/main.py
  - services/api/app/routers/telemetry.py
  - services/api/app/routers/users.py
  - services/api/app/routers/agent.py
  - services/knowledge_agent/tools/access.py
  - services/api/tests/test_owasp_controls.py
  - tests/pipelines/test_agent_tool_access.py
do_not_repeat:
  - Publish Redis, Qdrant, or Flower on 0.0.0.0
  - Set FLOWER_UNAUTHENTICATED_API back to true
  - Let a role of user call ticket_lookup or inventory_lookup
  - Leave GET /telemetry/report or operational telemetry writes anonymous
  - Let a non-admin list or read another staff user
  - Turn interactive API docs on without HEALTHCORE_EXPOSE_DOCS
  - Run useradd, ufw, or sshd changes on the Windows workstation
  - Log patient identifiers or clinical free text in the audit
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203.md
  - Overwrite memory-bank/evaluations/Results/SseNotifications-20261203-websocket.md
  - Overwrite memory-bank/evaluations/Results/RfpApproval-20261203.md
  - Save the OWASP rubric Results file before the human approves it
  - Close MS10 from this stamp
  - Rewrite PLAN-135 through PLAN-140
  - Commit on the human's behalf
  - Commit .env files
---

# HC-MS10-PLAN-141 — OWASP Top 10 Audit and Critical Remediation

## Decisions locked

- Categories are OWASP Top 10 2021, matched to the HealthCore cybersecurity briefing.
- The Linux host baseline lives in `deploy/hardening`. It is not applied on the Windows workstation.
- Public edge ports are 22, 80, and 443. Data, queue, Flower, and direct app ports stay on loopback.
- Flower starts only with `FLOWER_BASIC_AUTH=user:password` in the ignored environment.
- Anonymous telemetry is limited to pre-login events. The report requires a staff JWT.
- Agent tools that read tickets or stock require role `manager` or `admin`. Role `user` still gets policy answers.
- The rubric write-up stays in chat until the human approves a Results file. Do not overwrite today's SSE or RFP result files.

## Agent instructions

1. The human commits this work. Do not commit on their behalf.
2. Do not close MS10 from this stamp.
3. Do not rewrite PLAN-135 through PLAN-140.
4. Do not save `memory-bank/evaluations/Results/OwaspTop10-20261203.md` until the human approves the rubric in chat.
5. Do not overwrite the SSE, WebSocket, or RFP approval Results files from today.
6. Do not run `useradd`, `ufw`, or SSH changes on the developer workstation.
7. Do not commit `.env` or put a Flower password in the repository.
