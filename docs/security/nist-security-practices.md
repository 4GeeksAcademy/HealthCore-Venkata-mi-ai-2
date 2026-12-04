# HealthCore NIST security practices

**Date:** 2026-12-03  
**Standard:** NIST Cybersecurity Framework functions named in the challenge: Govern, Identify, Protect, Detect, Respond, Recover  
**Challenge:** [`docs/Project_Contexts/MS10-nist-security-practices.md`](../Project_Contexts/MS10-nist-security-practices.md)  
**Briefing:** [`docs/Project_Contexts/healthcore-cyber-BRIEFING.md`](../Project_Contexts/healthcore-cyber-BRIEFING.md)

HealthCore Digital runs 9 US clinics (Texas, Florida, Georgia) and 3 UK clinics (London and Manchester). A component that processes patient data is under HIPAA and UK GDPR at the same time. These are separate regimes. A US breach notice may take up to 60 days. A UK breach must be notified to the ICO within 72 hours. Each model vendor needs a HIPAA Business Associate Agreement and a UK GDPR Data Processing Agreement. Logs and model replies record that an action occurred. They do not record clinical content. Evidence uses synthetic ids such as `INC-0042`.

## Where a model receives external input

| Input | Where it enters | How it is separated from instructions |
|-------|-----------------|----------------------------------------|
| Staff question | `POST /agent/query`, `POST /knowledge/query`, compliance chat socket `WS /agent/chat/ws` | System instructions stay in the system message. The question is user content. `classify_input` runs before the model. |
| Retrieved policy chunk | `data/pipelines/rag.py` `build_prompt` | Chunks are sanitized and wrapped as untrusted data inside the user message. |
| Incident and inventory tool text | `services/knowledge_agent/nodes.py` `_tool_result` | String fields pass through `sanitize_tool_payload` before they are rendered. Tool calls are allowlisted and checked with Pydantic. Ticket ids come from the question, not from the model. |
| MCP tool payload | Same tool nodes, via the MCP incident client | Same sanitizer and the same allowlist. The client secret is read from the environment. |
| Institutional PDF text | `data/pipelines/rfp_intake/agents.py` | The classifier and section generators receive the extracted text as user content. PHI in a note is redacted before it is stored. |

## AI systems inventory

| Component | Built | Control owner | Third-party control |
|-----------|-------|---------------|---------------------|
| RAG over clinical protocols | Yes. `data/pipelines/rag.py`, collection `healthcore_knowledge` | Claire Whitfield | 4Geeks generation and embedding models, and Qdrant when `QDRANT_URL` is set. James Osei holds the HIPAA BAA and the UK GDPR DPA. Claire Whitfield owns what the assistant is allowed to say. |
| Compliance agent | Yes. `services/knowledge_agent`, `POST /agent/query` | Claire Whitfield | Same model vendor and the same BAA and DPA. |
| Compliance chat | Yes. `WS /agent/chat/ws` on the same agent | Claire Whitfield | Same model vendor and the same BAA and DPA. |
| Desk memory | Yes. SQLite `agent_memory.sqlite` | Claire Whitfield | None. The store is local. A fact is written only after a person confirms it. |
| MCP incident tool | Yes. Read-only ticket lookup | Dr. Marcus Reid | HealthCore's own MCP server. The client secret is `MCP_AGENT_CLIENT_SECRET` from the environment. |
| MCP inventory tool | Yes. Read-only stock lookup | Dr. Okonkwo | Same MCP server. No third-party model decides the stock numbers. |
| RFP intake, response, and approval | Yes. `data/pipelines/rfp_intake`, `rfp_response`, `rfp_approval` | Tom Callahan, Dr. Marcus Reid, and Claire Whitfield each approve their own section | Generation model: James Osei holds the BAA and the DPA. |
| Clinical documentation assistant | Not built. No SOAP or note generator | Dr. Marcus Reid would own it | No vendor is connected, so nothing can draft or send a note. |
| Automated referral and patient notice | Not built. No sender | Dr. Marcus Reid would own it | No vendor is connected, so nothing can notify a patient. |
| Patient-record access log | Not built. Operational telemetry is not a record-access log. `patient_id` is dropped from incident records | Claire Whitfield | None. |

## NIST functions

Each function has one concrete action from this cycle. Priority 1 is the control that is now in code. Later priorities are open gaps.

### Govern

Claire Whitfield is accountable for what the assistant may say. James Osei is accountable for the vendor agreements. The inventory above is the list of owners.

**Action (priority 1):** Keep this inventory as the owner list. A new model route is not done until it names a control owner and, when the model is external, the person who holds the BAA and the DPA. File: this report.

### Identify

The table and the input list above are the assessment. Desk memory and the RFP final document are the irreversible writes that exist. Clinical-note send, patient notice, cross-clinic history share, and referral or appointment changes are irreversible in the briefing and have no code path.

**Action (priority 1):** Review the input list when a new document, tool, or PDF flow is added, and add a row here before it calls a model.

### Protect

Staff questions on `POST /agent/query` and `POST /knowledge/query` are limited to 30 calls per 60 seconds per staff user (`AGENT_MODEL_RATE_LIMIT`, `AGENT_MODEL_RATE_WINDOW_SECONDS`). Over the limit the route returns HTTP 429 with "The assistant is receiving too many questions. Please wait a minute and try again." and does not call the model. A bad setting falls back to 30 and 60.

`POST /knowledge/query` runs `classify_input` before `pipeline.query()`. A blocked question returns the canned refusal and does not call the model. `POST /agent/query` already classifies inside the graph. Retrieved text and tool strings are sanitized. System instructions stay in the system message (`data/pipelines/rag.py` `build_prompt`).

Model and integration secrets are read from the environment: `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `QDRANT_API_KEY`, `QDRANT_URL`, `RAG_GENERATION_MODEL`, `RAG_EMBEDDING_MODEL`, `JWT_SECRET_KEY`, `SUPABASE_DATABASE_URL`, `DATABASE_URL`, `AGENT_SERVICE_EMAIL`, `AGENT_SERVICE_PASSWORD`, `MCP_AGENT_CLIENT_ID`, `MCP_AGENT_CLIENT_SECRET`, `MCP_TOKEN_URL`, `HEALTHCORE_MCP_URL`. `.env` and `.env.example` stay gitignored. `services/api/tests/test_nist_controls.py` `test_source_has_no_hardcoded_secrets` walks `services/`, `data/`, and `uis/` source and fails on a hardcoded key.

`require_human_confirmation` refuses a desk-memory write and an RFP final document when a person has not confirmed. The confirmed write still writes. There is no sender for a clinical note, a patient notice, or a referral status change.

**Action (priority 1):** The rate limit and the knowledge input check. Files: `services/api/app/core/rate_limit.py`, `services/api/app/routers/knowledge.py`, `services/api/app/routers/agent.py`.

### Detect

The compliance agent writes one `agent_runs` row and one `agent_steps` row per node. The default trace stores a hash and a length, not the question text (`tests/pipelines/test_agent_graph.py` `test_trace_omits_question_and_answer_text_by_default`). Tool steps record status, endpoint, and latency (`tests/pipelines/test_agent_tools.py` `test_tool_step_trace_shows_service_method_endpoint_and_latency`). The knowledge route logs the rule id, the action, and the question length. It does not log the question.

**Action (priority 1):** Keep the agent trace on for every `/agent/query` run. File: `services/knowledge_agent/trace_store.py`.

### Respond

A prompt injection on the knowledge route returns the canned refusal and HTTP 200. A burst returns HTTP 429 with the wait sentence. A classifier failure or a model outage returns HTTP 503 with "The knowledge assistant is temporarily unavailable. Please try again." None of those bodies include a traceback, a secret, or the question. An agent run that fails still returns the existing 503 or 500 sentence and a reference id.

If a breach is confirmed, US notice may take up to 60 days under HIPAA, and UK notice to the ICO is required within 72 hours under UK GDPR. This repository does not send that notice. The refusal and the trace are the record that a blocked action occurred.

**Action (priority 1):** `test_knowledge_jailbreak_does_not_call_the_model` and `test_agent_query_rate_limit_stops_before_the_runner` in `services/api/tests/test_nist_controls.py`.

### Recover

A model outage does not store a partial answer as policy. The staff member can ask again. The agent graph and the RFP approval graph already checkpoint their runs. An RFP final document is not written when confirmation is missing, so a failed approval cannot be recovered into a sent document.

**Action (priority 1):** `store_final_document` returns without writing when confirmation is false (`data/pipelines/rfp_approval/persist.py`). The knowledge outage path returns the unavailable sentence and does not call through to a stored answer.

## Gaps left open

| Gap | Risk | Mitigation |
|-----|------|------------|
| Staff access token stays in `localStorage` | Script on the staff origin can read the token | Leave the auth contract as it is this cycle. Staff pages are not on the public site. A later change can move the token to an httpOnly cookie. |
| Tool lookup is not limited to one clinic | A manager can read tickets for every branch | Tools stay read-only, and the desk role cannot call them. Clinic scope needs a clinic id on the staff row, which this cycle does not add. |
| Demo forgot-password still writes the reset link to the API log | A person with log access could use a demo reset link | Locked by PLAN-022. Not changed. The client response stays generic. |
| Linux host baseline is not installed on this Windows workstation | The files in `deploy/hardening` are not applied on the laptop used for this audit | The OWASP audit already records that limit. This cycle does not run `sshd` or `ufw` here. |
| Clinical-note, patient-notice, and referral senders are not built | No code path can perform those irreversible actions, so there is also no product workflow for them | The confirmation gate names the actions. There is no executor to call. Do not add a sender in this cycle. |

## What this cycle changed

Normal staff questions still return the same JSON and still call the model. The chat socket is not rate limited. JWT, SSE frames, RFP statuses, and the agent graph version are unchanged. The new failures are the 429 wait sentence, the canned refusal for a blocked knowledge question, and the existing 503 sentence when the classifier or the model fails.
