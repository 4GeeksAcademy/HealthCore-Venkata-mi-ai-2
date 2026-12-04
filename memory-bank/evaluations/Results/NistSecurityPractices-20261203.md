# NIST security practices — Evaluation

**Date:** 2026-12-03  
**Rubric:** MS10 Secure Practices for AI Integration — "What We Will Evaluate" (8 checks)  
**Implementation as of:** [HC-MS10-PLAN-143](../../plans/HC-MS10-PLAN-143-20261203-nist-security-practices.md)  
**Overall: 8/8 Pass.** This file does not close MS10.

| Doc | Path |
|-----|------|
| Challenge | [`docs/Project_Contexts/MS10-nist-security-practices.md`](../../../docs/Project_Contexts/MS10-nist-security-practices.md) |
| Company briefing | [`docs/Project_Contexts/healthcore-cyber-BRIEFING.md`](../../../docs/Project_Contexts/healthcore-cyber-BRIEFING.md) |
| NIST report | [`docs/security/nist-security-practices.md`](../../../docs/security/nist-security-practices.md) |
| Evidence tests | [`services/api/tests/test_nist_controls.py`](../../../services/api/tests/test_nist_controls.py) |

Saved after human approval on 2026-12-03. This file does not replace [OwaspTop10-20261203.md](./OwaspTop10-20261203.md), [SseNotifications-20261203.md](./SseNotifications-20261203.md), [SseNotifications-20261203-websocket.md](./SseNotifications-20261203-websocket.md), or [RfpApproval-20261203.md](./RfpApproval-20261203.md).

## Method

- Inventory and the six NIST functions are in the report. Owners and the HIPAA / UK GDPR rules come from the HealthCore cybersecurity briefing.
- `POST /knowledge/query` blocks an injection before the model. `POST /agent/query` returns HTTP 429 after the test cap and does not call the runner.
- Desk memory and the RFP final document refuse a write when confirmation is missing. A confirmed memory write still stores the fact.
- Pytest for the NIST file plus knowledge, agent, guardrails, memory, and RFP approval: **73 passed**.
- The backoffice Jest case for status 429 was not run. `uis/backoffice/node_modules` is not installed. `.env` was not part of the evidence. The human commits.

## Rubric

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | The AI systems inventory lists every component built so far, with an assigned owner | Pass | Report inventory. Built systems name Claire Whitfield, Dr. Marcus Reid, Dr. Okonkwo, Tom Callahan, or James Osei. Clinical notes, patient notices, and the patient-record access log are listed as not built, with an owner. |
| 2 | No API keys or credentials are hardcoded; all come from environment variables or a vault | Pass | `test_source_has_no_hardcoded_secrets`. Model and tool secrets are read from the environment. |
| 3 | At least one reproducible test shows a prompt injection blocked or neutralized | Pass | `test_knowledge_jailbreak_does_not_call_the_model`. The body is the canned refusal. The model function is not called. |
| 4 | At least one model endpoint has verifiable rate limiting | Pass | `test_agent_query_rate_limit_stops_before_the_runner`. The third call returns 429 with the wait sentence. The runner is not called. |
| 5 | There is verifiable logging of at least one agent's decisions and actions | Pass | `services/knowledge_agent/trace_store.py`. `test_trace_is_queryable_from_disk_after_the_run`. The default trace stores a hash, not the question text. |
| 6 | Identified irreversible actions require human confirmation before executing | Pass | `test_memory_persist_refuses_without_confirmation` and `test_rfp_final_document_refuses_without_confirmation`. Clinical-note and patient-notice senders are not built. |
| 7 | The NIST report covers all six functions with at least one concrete action per function | Pass | Govern, Identify, Protect, Detect, Respond, and Recover each name a priority-1 action in the report. |
| 8 | The report explicitly references the briefing's regulatory framework | Pass | HIPAA, US notice up to 60 days, and a BAA. UK GDPR, ICO notice within 72 hours, and a DPA. |

## Noted limits (accepted in this save)

1. The staff token stays in `localStorage`. Tool lookup is not limited to one clinic. The demo reset link is still logged. The Linux host baseline was not installed on this Windows workstation.
2. The backoffice Jest file for the 429 sentence was not run. `uis/backoffice/node_modules` is not installed.
3. The compliance chat socket is not rate limited. Ordinary staff questions still use the same model path.

## Agent instructions

1. Canonical NIST eval: this file. Official rubric score: **8/8 Pass**.
2. Do not overwrite [OwaspTop10-20261203.md](./OwaspTop10-20261203.md), [SseNotifications-20261203.md](./SseNotifications-20261203.md), [SseNotifications-20261203-websocket.md](./SseNotifications-20261203-websocket.md), or [RfpApproval-20261203.md](./RfpApproval-20261203.md).
3. Do not append another copy of this file for the same approval.
4. Do not treat this as an MS10 milestone close.
5. Do not rewrite PLAN-135 through PLAN-143.
6. The human commits. Do not commit on their behalf. Do not commit `.env` files.
