# HealthCore — Progress

**Last updated:** 2026-12-03  
**Latest stamped plan:** [HC-MS10-PLAN-144](./plans/HC-MS10-PLAN-144-20261203-nist-security-eval-save.md) (`implemented`, MS10, docs)  
**Prior plan stamp:** [HC-MS10-PLAN-143](./plans/HC-MS10-PLAN-143-20261203-nist-security-practices.md) (`implemented`, MS10, implementation)  
**Prior completed stamp:** [HC-MS10-PLAN-142](./plans/HC-MS10-PLAN-142-20261203-owasp-top10-eval-save.md) (`implemented`, MS10, docs)  
**Latest milestone eval:** [MS5_Project_Eval](./evaluations/MS5_Project_Eval.md) (`complete` — official rubric **8/8 Pass**, re-run 2026-09-11 ORM-first)

## Today’s update (2026-12-03)

**NIST security practices eval save (PLAN-144):** Human approved. Official rubric **8/8 Pass**: [Results/NistSecurityPractices-20261203.md](./evaluations/Results/NistSecurityPractices-20261203.md). Does not replace the OWASP, SSE, WebSocket, or RFP approval files from today. Does not close MS10. The human commits.

**NIST security practices (PLAN-143):** The report is [`docs/security/nist-security-practices.md`](../docs/security/nist-security-practices.md). It lists every AI component with an owner and maps HIPAA (60 days, BAA) and UK GDPR (ICO within 72 hours, DPA). `POST /agent/query` and `POST /knowledge/query` allow 30 calls per minute per staff user. A blocked knowledge question never calls the model. Desk memory and the RFP final document still require a person. Pytest for the NIST file plus knowledge, agent, guardrails, memory, and RFP approval: **73 passed**. The backoffice Jest file was not run (`node_modules` is not installed). Human approved the rubric under PLAN-144. Does not close MS10. The human commits.

**OWASP Top 10 eval save (PLAN-142):** Human approved. Official rubric **6/6 Pass**: [Results/OwaspTop10-20261203.md](./evaluations/Results/OwaspTop10-20261203.md). Does not replace the SSE, WebSocket, or RFP approval files from today. Does not close MS10. The human commits.

**OWASP Top 10 audit (PLAN-141):** Host baseline forbids root SSH, adds `healthcore-ops`, splits code, logs, and secrets, and allows only ports 22, 80, and 443. Critical fixes: telemetry report and operational writes need a staff token, staff directory reads are admin-or-self, desk role cannot call ticket or inventory tools, Flower requires basic auth, and data/admin ports bind to loopback. Report: [`docs/security/owasp-top10-audit.md`](../docs/security/owasp-top10-audit.md). Pytest OWASP set **36 passed**; chat, tools, and graph **71 passed**. The Windows workstation was not the Linux host, so `sshd` and `ufw` were not applied there. Human approved the rubric under PLAN-142. Does not close MS10. The human commits.

**WebSocket chat eval save (PLAN-140):** Human approved. Official rubric **7/7 Pass**: [Results/SseNotifications-20261203-websocket.md](./evaluations/Results/SseNotifications-20261203-websocket.md). Part 1 stays [Results/SseNotifications-20261203.md](./evaluations/Results/SseNotifications-20261203.md) at **6/6 Pass**. Does not close MS10. The human commits.

**WebSocket compliance chat (PLAN-138 plan, PLAN-139 implementation):** Staff ask the existing compliance assistant on `/knowledge` over a JWT WebSocket. Tokens arrive as `token_chunk`. An interrupt stops that reply, keeps it `interrupted`, and the next answer is a new turn. Reconnect with the same `session_id` restores the transcript. Chat pytest **8 passed**. Agent pytest with the chat file **20 passed**. RFP pytest with the chat file **23 passed**. The page was not clicked (`node_modules` is not installed). Human approved the rubric under PLAN-140. Does not close MS10.

**SSE notifications eval save (PLAN-137):** Human approved. Official rubric **6/6 Pass**: [Results/SseNotifications-20261203.md](./evaluations/Results/SseNotifications-20261203.md). Does not close MS10. The human commits.

**SSE notifications (PLAN-135 plan, PLAN-136 implementation):** A new proposal ticket is pushed to the RFP screen when it is stored as `analyzing`. The same JWT stream can also send `kpi_threshold_alert` when a location denial rate is above 10 percent or a no-show rate is above 25 percent. API pytest for notifications and RFP routes **15 passed**. The backoffice page was not clicked (`node_modules` is not installed). Human approved the rubric under PLAN-137. Does not close MS10.

**SSE notifications plan (PLAN-135):** Revenue Cycle should see a new proposal ticket without refreshing. The stream is JWT-protected SSE on the existing API. `rfp_ticket_created` fires when a ticket is stored as `analyzing`. The optional alert is `kpi_threshold_alert` when a location denial rate is above 10 percent or a no-show rate is above 25 percent. Results stay in chat until the human approves them. Does not close MS10.

**RFP approval re-check (PLAN-134):** The local briefing file matches the last commit. No approval implementation file was edited. Part 3 pytest re-run **13 passed in 4.26s**. Official rubric stays **12/12 Pass**: [Results/RfpApproval-20261203.md](./evaluations/Results/RfpApproval-20261203.md). Does not close MS9.

**RFP approval eval save (PLAN-133):** Human approved. Official rubric **12/12 Pass**: [Results/RfpApproval-20261203.md](./evaluations/Results/RfpApproval-20261203.md). Does not close MS9. The human commits.

**RFP approval (PLAN-131 plan, PLAN-132 implementation):** Revenue Cycle can send an evaluation-closed ticket for sign-off. Tom Callahan, Dr. Marcus Reid, and Claire Whitfield each pause on their own checkpoint. Approving one department leaves the others interrupted. Claire Whitfield stops a proposal that still has patient information or the wrong privacy clause. Tom Callahan stops a proposal whose clinic capacity does not cover the stated population. The final document is stored only after all three approve, and the ticket becomes `done`. Part 3 pytest **13 passed**. Part 1 and Part 2 RFP pytest **13 passed**. API pytest **9 passed**. The fixture script printed a done proposal. The backoffice page was not clicked through (`node_modules` is not installed). Human approved the rubric under PLAN-133. Does not close MS9.

## Today’s update (2026-11-18)

**RFP response eval save (PLAN-130):** Human approved. Official rubric **9/9 Pass**: [Results/RfpResponse-20261118.md](./evaluations/Results/RfpResponse-20261118.md). Does not close MS9. The human commits.

**RFP response generation (PLAN-128 plan, PLAN-129 implementation):** Revenue Cycle can draft a pricing section for revenue, clinical, and compliance from the Part 1 handoff. The draft is not taken from the PDF. Readability, relevance, and the briefing rules run together. A failed section goes back to its generator at most twice. The last redacted draft and its evaluation stay on the ticket. If the limit is hit, the ticket is `needs_human_review`. If every section passes, the ticket stays `under_evaluation` with `part2_outcome` `passed`. Part 3 statuses are not set. Pipeline pytest **31 passed**. API pytest was not run here (no FastAPI in this environment). The backoffice page was linted and typechecked, and was not clicked through. Human approved the rubric under PLAN-130. Does not close MS9.

## Today’s update (2026-11-16)

**RFP intake eval save (PLAN-127):** Human approved. Official rubric **12/12 Pass**: [Results/RfpIntake-20261116.md](./evaluations/Results/RfpIntake-20261116.md). Does not close MS9. The human commits.

**RFP intake (PLAN-125 plan, PLAN-126 implementation):** Revenue Cycle can upload an institutional PDF in the backoffice. The existing API stores it, returns 202, and a dedicated `rfp_intake` graph classifies it and splits notes across revenue, clinical, and compliance. Results stay in SQLModel for Supabase. Pipeline pytest **18 passed**. API pytest **4 passed**. This session had no model key and no Supabase URL, so a live upload ended `failed` / `classifier_unavailable` rather than `intake_complete`. Human approved the rubric under PLAN-127. Does not close MS9.

## Today’s update (2026-11-13)

**Centralized Incident Manager eval save (PLAN-124):** Human approved. Official rubric **22/22 Pass**: [Results/CentralizedIncidentManager-20261113.md](./evaluations/Results/CentralizedIncidentManager-20261113.md). Does not close MS5. The human commits.

**Centralized Incident Manager (PLAN-122 plan, PLAN-123 implementation):** BRIEFING at [`docs/Project_Contexts/healthcore-incident-manager-BRIEFING.md`](../docs/Project_Contexts/healthcore-incident-manager-BRIEFING.md). Shared package `packages/shared/healthcore_incidents/`, `scripts/seed_incidents.py`, manager API (CRUD + lifecycle + summary), backoffice register/list/summary, MCP/agent adapters. Seed summary matches BRIEFING (94). Pytest incidents **9 passed**; agent tools **45 passed**. Does not close MS5.

**Agent harness eval save (PLAN-121):** Human approved. Official rubric **9/9 Pass**: [Results/HarnessGuardrails-20261113.md](./evaluations/Results/HarnessGuardrails-20261113.md). Does not close MS8. The human commits.

**Agent harness implementation (PLAN-119 plan, PLAN-120 implementation):** MS8 Part 2 (#SEC-114). Same coordinator agent; `GRAPH_VERSION` `knowledge-agent/3`; input/output/external guards; PHI-on-output; `GET /agent/guardrails/summary`. Pytest agent pipelines **198 passed, 10 skipped**; API agent **12 passed**. Does not close MS8.

**Agent harness plan (PLAN-119):** BRIEFING archived at [`docs/Project_Contexts/healthcore-harness-BRIEFING.md`](../docs/Project_Contexts/healthcore-harness-BRIEFING.md). Design: [`docs/agent/agent-guardrails.md`](../docs/agent/agent-guardrails.md).

## Today’s update (2026-11-09)

**Agent memory eval save (PLAN-118):** Human approved. Official rubric **11/11 Pass**: [Results/AgentMemory-20261109.md](./evaluations/Results/AgentMemory-20261109.md). Does not close MS8. The human commits.

**Agent memory (PLAN-116 plan, PLAN-117 implementation):** The coordinator agent can propose one operational fact, wait for a classified yes / no / edit, and store only what was approved. The store is SQLite `agent_memory.sqlite`, not Qdrant `healthcore_knowledge` and not the Celery Redis broker. Patient information is refused before it is shown, stored, or sent to the model. Pytest memory + graph + tools **79 passed**. Agent API + recorded evals **111 passed, 10 skipped**. Does not close MS8.

## Today’s update (2026-11-06)

**MCP server eval save (PLAN-115):** Human approved. Official rubric **8 Pass, 1 Not run** (Codespaces MCP Playground was not opened): [Results/MCPServer-20261106.md](./evaluations/Results/MCPServer-20261106.md). Does not close MS7. The human commits.

**Secret ignore (PLAN-114):** `.gitignore` now covers `.env`, `.env.*`, private keys, and credential JSON in every directory. `.env` is not tracked. Does not close MS7.

**MCP server alignment (PLAN-113):** The agent package no longer has a direct Incidents Manager client. Ticket questions go through the MCP server. A missing tool scope returns MCP Auth's `missing_required_scopes` body. The agent sends `mcp-protocol-version` unless `MCP_STRIP_PROTOCOL_HEADER=1`. Re-run: MCP and agent mechanics **66 passed**. Incident API tests were not run (no FastAPI in the root environment). MCP Playground was not opened. Does not close MS7.

## Today’s update (2026-11-04)

**Agent external tools eval save (PLAN-110):** Human approved. Official rubric **9/9 Pass** (8 required + inventory stretch) on a live trace: [Results/LangGraphExternalTools-20261104.md](./evaluations/Results/LangGraphExternalTools-20261104.md). Does not close MS7.

**Agent external tools (PLAN-108 plan, PLAN-109 implementation):** Support Agent with LangGraph Part 2. The incident manager gains read-only `GET /api/incidents` and `GET /api/incidents/{id}` (no `patient_id`). The agent gains the typed, GET-only tools `ticket_lookup` and `inventory_lookup` (stretch). They use a service-account JWT from env and a 4.0 s deadline. The new nodes are `plan_sources` (LLM planner with a rules fallback), `tool_fallback` (honest reply, never a status), and `compose_answer` (tool facts verbatim). The trace records sources in order. Live trace evals: **101 passed, 10 skipped**, AG09–AG19 included. Mechanics **76 passed**, API **87 passed**. Does not close MS7.

**LangGraph agent live trace (PLAN-107):** Re-recorded against the live 4Geeks models; `setup()` indexed 14 chunks. Evals **33 passed, 1 skipped** (blank question has no retrieve step). The Humana case passes: the agent will not confirm the insurer and refers to Tom Callahan. The Results file is updated in place: **11/11 Pass** on a live trace. Does not close MS7.

**LangGraph agent eval save (PLAN-106):** Human approved. Official rubric **11/11 Pass**: [Results/LangGraphAgent-20261104.md](./evaluations/Results/LangGraphAgent-20261104.md). Grounding was checked against an offline trace. Re-record `--mode live` before the PR. Does not close MS7.

**Knowledge agent on LangGraph (PLAN-104/105):** Support Agent with LangGraph Part 1, brief at [`docs/Project_Contexts/SupportAgentwithLangGraph_1.md`](../docs/Project_Contexts/SupportAgentwithLangGraph_1.md). The coordinator RAG now runs as a compiled graph in `services/knowledge_agent/`. Nodes: `receive_question`, `retrieve`, `generate_answer`, `no_context_answer`, `reject_question`. Two conditional edges: a blank question goes to reject, and empty context goes to the honest answer. The graph is validated at build time and compiled in the API lifespan. SQLite checkpoints are written per step and a failed run can be resumed. Every run writes to the SQLite trace. `POST /agent/query` sits next to the unchanged `/knowledge/query`. Nodes reuse `retrieve()` and `generate_answer()` from `data/pipelines/rag.py`. Evals run against the recorded trace: **29 passed, 5 skipped**. Graph mechanics **18 passed**, RAG tests **13 passed**, API **79 passed**. The trace fixture was recorded **offline** (no `.env` or Docker in session). Re-record `--mode live` before the PR. Eval Results pending human approval. Design: [`docs/agent/langgraph-agent.md`](../docs/agent/langgraph-agent.md). Does not close MS7.

## Today’s update (2026-11-02)

**RAG eval save (PLAN-103):** Human approved. Official rubric **17/17 Pass**: [Results/RAGKnowledgeBase-20261102.md](./evaluations/Results/RAGKnowledgeBase-20261102.md). Recall@3 **100%** at `min_score` 0.30, 14 chunks. Does not close MS7 (PR `feat: rag knowledge base` and tech-lead sign-off pending).

**Coordinator knowledge base RAG (PLAN-101/102):** Milestone 7, English RAG briefing. Priya Nair's coordinators ask policy questions at `/knowledge` in the backoffice. `POST /knowledge/query` calls `query()` = `retrieve()` + `generate_answer()` and returns `{answer}` only. Qdrant `healthcore_knowledge` holds **14 chunks** from the four policy documents in `docs/company-knowledge-base/`. Models come from the 4Geeks team allowlist: `pplx-embed-v1-0.6b` embeddings (1024-d) and `gpt-6-luna` generation. `min_score` is **0.30**. Live Recall@3 is **100%** (16/16). Pytest RAG **17 passed**, API suite **71 passed**. Design doc: [`docs/rag/rag-design.md`](../docs/rag/rag-design.md). Rubric saved under PLAN-103. Does not close MS7.

## Today’s update (2026-10-28)

**Regression model eval save (PLAN-100):** Human confirmed. Official rubric **6/6 Pass** for the yearly-lift forest: [Results/RegressionModelEval-20261028.md](./evaluations/Results/RegressionModelEval-20261028.md). Better than the dollar-target review (overfitting, validation RMSE 162,325 ± 28,770 USD). Approved validation RMSE **131,697 ± 15,999 USD**, label **well fitted**. Does not close MS6.

**Yearly lift evaluation (PLAN-099):** Same five folds and the same fixed block as PLAN-098. The forest learns `revenue_usd / revenue_lag_12` (400 trees, depth 6, leaf size 3) and the score is still dollars. Label **well fitted**. Validation RMSE **131,697 ± 15,999 USD**, was **162,325 ± 28,770 USD**. Largest-prefix gap **2.6** points, was **4.8**. Dollar-target artifacts kept at `data/eval/evaluation_report_dollar.md` and `data/eval/learning_curve_dollar.png`. `make_model()` unchanged. Pytest time-series CV **4 passed**. Results saved under PLAN-100. Does not close MS6.

**Regression model evaluation (PLAN-098):** Formal review of the PLAN-095 dollar forest. Five `TimeSeriesSplit` folds on 2016–2023 only. Validation RMSE **162,325 ± 28,770 USD**. Learning curve labeled the forest **overfitting** (training RMSE 1.3%, validation RMSE 6.2%). That report now lives at `data/eval/evaluation_report_dollar.md`. Does not close MS6.

**Regression model evaluation plan (PLAN-097):** Locked the fold rules, the RMSE choice, and the fit labels before the run. Implemented under PLAN-098.

## Today’s update (2026-10-26)

**Sales forecast eval (PLAN-096):** Official rubric **9/9 Pass**, saved after human confirm: [Results/SalesForecast-20261026.md](./evaluations/Results/SalesForecast-20261026.md). Pytest split + causality **2 passed**. Test RMSE **5.5%** (184,661 USD). Does not close MS6.

**Tighter revenue forecast (PLAN-095):** Same Random Forest, same `revenue_usd` target, same causal features, same 8/2 split. Leaves may be one training month (400 trees, `random_state=42`). Test RMSE **5.5%** (184,661 USD), was 5.8%. PSI **0.584**. Gini **0.900**. K² **0.247** (p = 0.884). Five 2025 months sit above the 2016–2023 peak, so the tree cannot reach those dollar levels. Rubric saved under PLAN-096. Does not close MS6.

**Monthly revenue forecast (PLAN-094):** First forest. Test RMSE was **5.8%** (195,205 USD). Superseded for the fit settings by PLAN-095. Split, features, and dataset unchanged.

**Monthly revenue forecast plan (PLAN-093):** Finance RFI for Dr. Okonkwo and Tom Callahan. Official consolidated series, causal features, 8-year / 2-year split. Implemented under PLAN-094.

## Today’s update (2026-10-16)

**Message Queue implementation (PLAN-092):** Ticket `#DEV-55`. Compose `redis` + `worker` + `flower`; `services/celery_app.py` + `services/tasks/pipeline.py`; `POST /reporting/pipeline-runs` → **202** + `task_id`; `GET /tasks/{task_id}`; SQL `task_dead_letters` DLQ with `max_retries=3` + exponential backoff. Pytest reporting + tasks **7 passed**. Docker Desktop was not running in-session for live Flower — start with `docker compose up -d redis worker flower`. Eval Results pending human approval. Does not close MS6.

**Message Queue plan (PLAN-090/091):** Ticket `#DEV-55` brief archived at [`docs/Project_Contexts/MessageQueue.md`](../docs/Project_Contexts/MessageQueue.md). Plan locked `POST /reporting/pipeline-runs` → Celery + Redis + Flower. Implemented under PLAN-092.

## Today’s update (2026-10-14)

**Background Processes eval re-run (PLAN-089):** Official rubric still **10/10 Pass**. Same-day file overwritten: [Results/BackgroundProcesses-20261014.md](./evaluations/Results/BackgroundProcesses-20261014.md). Pytest jobs **8 passed**; smoke covered success, duplicate skip, and processing-lock abort. Does not close MS6.

**CONTEXT-healthcore gaps (PLAN-087/088):** Additive only. Product `category`/`expiry_date`; order `clinic_id`/`country`/`department`; `supply_expiry_flagged` emitter; telemetry allowlists + `event-schemas.json`; seed expanded to **10** SKUs across four categories with US/UK clinics. Inventory/cache pytest **21 passed**; jobs **8 passed**. Does not close MS6.

**Background Processes eval (PLAN-086):** Official rubric **10/10 Pass**, saved after human confirm: [Results/BackgroundProcesses-20261014.md](./evaluations/Results/BackgroundProcesses-20261014.md). Same-day re-evals overwrite that file only. Does not replace pipeline or telemetry evals. Does not close MS6.

**Background Processes implementation (PLAN-085):** Ticket `#DEV-53`. `services/job_runner` + `job_runs` (`pending`→`processing`→`completed`|`failed`), `scripts/nightly_export.py` (CSV backup under `data/raw/`, subprocess `data/pipelines/pipeline.py`), crontab documented in `scripts/README.md`. Pytest `tests/jobs/test_nightly_export.py` **8 passed**. Rubric saved under PLAN-086. Does not close MS6.

**Background Processes CONTEXT (PLAN-084):** Docs only. Archived Ticket `#DEV-53` brief at [`docs/Project_Contexts/BackgroundProcesses.md`](../docs/Project_Contexts/BackgroundProcesses.md).

## Today’s update (2026-10-09)

**Pipeline subflows/tests eval (PLAN-083):** Official rubric **12/12 Pass**, saved after human confirm: [Results/PipelineSubflowsTests-20261009.md](./evaluations/Results/PipelineSubflowsTests-20261009.md). Same-day re-evals overwrite that file only. Does not replace Part 1 design, Part 2 resilience, or telemetry evals. Does not close MS5.

**Subflows / tests / dashboard (PLAN-082):** Main flow in `data/pipelines/pipeline.py` invokes domain-named Prefect subflows; pure KPI helpers in `data/process/clinic_supply_kpis.py`; unit tests in `tests/pipelines/test_pipeline.py`; backoffice `/reporting` for the four Monthly Clinic Supply KPIs. Does not change `services/telemetry/analysis.py` or `GET /telemetry/report`. Rubric saved under PLAN-083. Does not close MS5.

**Subflows CONTEXT (PLAN-081):** Docs only. Brief at [`docs/Project_Contexts/CONTEXT-subflows-tests.md`](../docs/Project_Contexts/CONTEXT-subflows-tests.md).

## Today’s update (2026-10-07)

**Pipeline resilience eval (PLAN-080):** Official rubric **14/14 Pass**, saved after human confirm: [Results/PipelineResilience-20261007.md](./evaluations/Results/PipelineResilience-20261007.md). Same-day re-evals overwrite that file only. Does not replace Part 1 design or telemetry evals. Does not close MS5.

**Resilience pipeline (PLAN-079):** Prefect flow `monthly_clinic_supply_performance` with extract/transform/load, optional eval snapshot, retries, transform cache, upsert into `reporting.monthly_clinic_supply_performance`, CLI `python data/pipelines/pipeline.py`, JWT routes under `/reporting/*`. Option A: `data/raw/monthly_clinic_supply_events.json` when live telemetry has no accepted rows. Does not change `services/telemetry/analysis.py` or `GET /telemetry/report`. Rubric saved under PLAN-080. Does not close MS5.

**Resilience pipeline CONTEXT (PLAN-078):** Docs only. Brief at [`docs/Project_Contexts/CONTEXT-resilience-pipeline.md`](../docs/Project_Contexts/CONTEXT-resilience-pipeline.md).

## Today’s update (2026-10-05)

**Pipeline design eval (PLAN-077):** Official rubric **12/12 Pass**, saved after human confirm: [Results/PipelineDesign-20261005.md](./evaluations/Results/PipelineDesign-20261005.md). Same-day re-evals overwrite that file only. Does not replace telemetry plan, capture, storage, or report evals. Does not close MS5.

**Business performance pipeline design (PLAN-076):** Design only. [`data/pipelines/PIPELINE_DESIGN.md`](../data/pipelines/PIPELINE_DESIGN.md). Monthly Clinic Supply Performance Report for Dr. Okonkwo and Claire. Source is read-only `telemetry_events`. Destination is `reporting.monthly_clinic_supply_performance`. Does not change `services/telemetry/analysis.py` or `GET /telemetry/report`. Part 1 rubric saved under PLAN-077. Does not close MS5.

**Business performance pipeline CONTEXT (PLAN-075):** Docs only. Brief at [`docs/Project_Contexts/CONTEXT-data-pipeline.md`](../docs/Project_Contexts/CONTEXT-data-pipeline.md).

## Today’s update (2026-09-30)

**Telemetry report eval (PLAN-074):** Official rubric **10/10 Pass**, saved after human confirm: [Results/TelemetryReport-20260930.md](./evaluations/Results/TelemetryReport-20260930.md). Same-day re-evals overwrite that file only. Does not replace plan, capture, or storage evals. Does not close MS5.

**Telemetry technical report (PLAN-073):** `services/telemetry/analysis.py` plus cached `GET /telemetry/report`. Metrics: events per day, error rate by type, API latency per day, login failure rate. Backoffice page `/telemetry`. Brief at [`docs/Project_Contexts/Telemetry_technical_report.md`](../docs/Project_Contexts/Telemetry_technical_report.md). Supabase has 48 stored events, including technical ones. Pytest **64 passed**.

## Today’s update (2026-09-28)

**Telemetry storage eval (PLAN-072):** Official rubric **8/8 Pass**, saved after human confirm: [Results/TelemetryStorage-20260928.md](./evaluations/Results/TelemetryStorage-20260928.md). Same-day re-evals overwrite that file only. Does not replace plan/capture evals. Does not close MS5.

**Telemetry storage (PLAN-071):** Stub replaced. `POST /telemetry/events` validates each event with unchanged `TelemetryEvent`, bulk-inserts into Supabase `telemetry_events`, returns `{received, stored, rejected}`. Indexes on `timestamp`, `event_type`, GIN on `tags`. Frontend unchanged. Pytest **61 passed**.

**Telemetry storage CONTEXT (PLAN-070):** Docs only. Brief at [`docs/Project_Contexts/CONTEXT-telemetry-storage.md`](../docs/Project_Contexts/CONTEXT-telemetry-storage.md).

**Inventory backend switch (PLAN-069):** `INVENTORY_BACKEND=tinydb|supabase`. TinyDB uses `inventory.json`. Supabase uses decrypted `SUPABASE_DATABASE_URL` and creates `medical_supply` / order tables on startup. Auth/suppliers stay TinyDB. Supabase inventory connect succeeded; telemetry storage is PLAN-071.

## Today’s update (2026-09-25)

**Telemetry capture eval (PLAN-068):** Official rubric **12/12 Pass**, saved after human confirm: [Results/TelemetryCapture-20260925.md](./evaluations/Results/TelemetryCapture-20260925.md). Same-day re-evals overwrite that file only. Does not replace the 2026-09-23 plan eval. Does not close MS5.

**Telemetry URL (PLAN-067):** `track()` reads only `NEXT_PUBLIC_TELEMETRY_ENDPOINT`. The value is still `/hc-api/telemetry/events`. Event names, allowlists, login, and inventory flows are unchanged.

**Backoffice dev origin (PLAN-066):** `allowedDevOrigins` includes `127.0.0.1`. Without it, Next blocked the page scripts, so Register and Login reloaded the form instead of submitting. UI container restarted.

**Telemetry stub GET (PLAN-065):** Opening `/hc-api/telemetry/events` in the browser is a GET. It returns a 200 HTML page so the address is visible. Batches remain POST and are still not stored.

**Frontend telemetry capture (PLAN-064):** Stub `POST /telemetry/events` returns `{ "received": N }` and does not persist. Backoffice `track()` in `uis/backoffice/lib/telemetry.ts` batches every 10 seconds or 20 events and flushes with `sendBeacon` on hide. Mandatory and identified events from the approved plan are wired, plus `web_vital_recorded`. Pytest telemetry + inventory **14 passed**. A batch posted to `http://127.0.0.1:3001/hc-api/telemetry/events` returned **200** `{"received":1}`. Does not close MS5.

**Frontend telemetry capture CONTEXT (PLAN-063):** Docs only. Brief at [`docs/Project_Contexts/CONTEXT-telemetry-frontend-capture.md`](../docs/Project_Contexts/CONTEXT-telemetry-frontend-capture.md).

## Today’s update (2026-09-23)

**Telemetry plan eval (PLAN-062):** Official rubric **10/10 Pass**, saved after human confirm: [Results/TelemetryPlan-20260923.md](./evaluations/Results/TelemetryPlan-20260923.md). Same-day re-evals overwrite that file only. Does not close MS5.

**Page load event (PLAN-061):** Identified event `page_load_recorded` added to the telemetry plan and schema. Still no emitters.

**Telemetry plan (PLAN-060):** Design only. Catalogue and draft-07 schemas at [`docs/telemetry/telemetry-plan.md`](../docs/telemetry/telemetry-plan.md) and [`docs/telemetry/event-schemas.json`](../docs/telemetry/event-schemas.json). No emitters.

**Inventory telemetry gaps (PLAN-059):** `POST /inventory/products` returns 400 when the raw JSON contains `stock` or `current_stock` and does not insert. Successful outbound JSON includes `threshold_crossed` from live before/after stock. Pytest **57 passed**.

**Telemetry plan CONTEXT (PLAN-058):** Brief at [`docs/Project_Contexts/CONTEXT-telemetry-plan.md`](../docs/Project_Contexts/CONTEXT-telemetry-plan.md).

## Today’s update (2026-09-21)

**Caching eval re-run (PLAN-057):** Official rubric still **8/8 Pass**. Same-day file overwritten (only one result): [Results/Caching-20260921.md](./evaluations/Results/Caching-20260921.md). Live Chrome: `/incidents` CSV 100/94/6; `/suppliers` 15 vendors after `/hc-api` join fix.

**Caching eval (PLAN-056):** First same-day save **8/8 Pass**; superseded in-place by PLAN-057 overwrite of the same Results file.

**Caching implementation (PLAN-055):** CONTEXT at [`docs/Project_Contexts/Performance_Optimisation_Caching.md`](../docs/Project_Contexts/Performance_Optimisation_Caching.md). Report at [`docs/CACHING_REPORT.md`](../docs/CACHING_REPORT.md). In-process TTL cache on `GET /suppliers` (60s) and `GET /inventory/products` (30s) with write invalidation. Outbound stock checks stay on live SQL. Backoffice lazy-loads incident analyzer and supplier directory; `useMemo` on directory spend/status and low-stock ranking. Load seeder + timing middleware. Pytest **55 passed**.

## Rubric mapping (MS4)

- `uis/website` → **`uis/healthcore`**
- Milestone 2 in backoffice → **`src/utils`** TypeScript (denial / no-show / CME) visible on **`/ops`** and home panel  
  (hiring tracker is separate — not Milestone 2)

## Today’s update (2026-09-18)

**Backend serialization eval (PLAN-054):** Official rubric **6/6 Pass**, saved after human confirm: [Results/BackendSerialization-20260918.md](./evaluations/Results/BackendSerialization-20260918.md).

**Backend serialization (PLAN-053):** CONTEXT at [`docs/Project_Contexts/CONTEXT-backend-serialization-audit.md`](../docs/Project_Contexts/CONTEXT-backend-serialization-audit.md). Audit table at [`docs/serialization-audit.md`](../docs/serialization-audit.md). `GET /health`, incidents analyze, and `DELETE /users` now use Pydantic models. Register / user list JSON omit email; `/auth/me` and inventory `created_by` keep email. CSV export stays a file download.

## Current state

| Area | Status |
|------|--------|
| NIST security practices | **Implemented** (PLAN-143) — inventory, rate limit, knowledge input check, confirmation gate; eval → [Results/NistSecurityPractices-20261203.md](./evaluations/Results/NistSecurityPractices-20261203.md) (**8/8 Pass**). Does not close MS10. |
| OWASP Top 10 audit | **Implemented** (PLAN-141) — host baseline plus critical fixes; eval → [Results/OwaspTop10-20261203.md](./evaluations/Results/OwaspTop10-20261203.md) (**6/6 Pass**). Does not close MS10. |
| WebSocket compliance chat (Part 2) | **Implemented** (PLAN-138–139) — JWT socket, `token_chunk`, interrupt, reconnect on `session_id`; eval → [Results/SseNotifications-20261203-websocket.md](./evaluations/Results/SseNotifications-20261203-websocket.md) (**7/7 Pass**). Does not close MS10. |
| SSE notifications (Part 1) | **Implemented** (PLAN-135–136) — JWT SSE for `rfp_ticket_created` and optional `kpi_threshold_alert`; eval → [Results/SseNotifications-20261203.md](./evaluations/Results/SseNotifications-20261203.md) (**6/6 Pass**). Does not close MS10. |
| RFP approval (Part 3) | **Implemented** (PLAN-131–132) — per-department interrupt, briefing arbitration, final document on `done`; eval → [Results/RfpApproval-20261203.md](./evaluations/Results/RfpApproval-20261203.md) (**12/12 Pass**). Does not close MS9. |
| RFP response (Part 2) | **Implemented** (PLAN-128–129) — department drafts, parallel evaluation, iteration limit, `needs_human_review`; eval → [Results/RfpResponse-20261118.md](./evaluations/Results/RfpResponse-20261118.md) (**9/9 Pass**). Does not close MS9. |
| RFP intake (Part 1) | **Implemented** (PLAN-125–126) — `/rfp` upload, dedicated `rfp_intake` graph, SQLModel tickets; eval → [Results/RfpIntake-20261116.md](./evaluations/Results/RfpIntake-20261116.md) (**12/12 Pass**). Does not close MS9. |
| Coordinator desk memory | **Implemented** (PLAN-116–117) — episodic SQLite beside the same graph; PHI refused; eval → [Results/AgentMemory-20261109.md](./evaluations/Results/AgentMemory-20261109.md) (**11/11 Pass**). Does not close MS8. |
| Agent harness / guardrails | **Implemented** (PLAN-119–120) — input/output/external guards, PHI-on-output, summary endpoint; `knowledge-agent/3`; eval → [Results/HarnessGuardrails-20261113.md](./evaluations/Results/HarnessGuardrails-20261113.md) (**9/9 Pass**). Does not close MS8. |
| Coordinator knowledge agent (LangGraph) | **Implemented** (PLAN-104–105; external tools PLAN-109) — `services/knowledge_agent`, `POST /agent/query`, ticket and inventory tools, trace evals 101 passed / 10 skipped (live trace, PLAN-109); Part 1 eval → [Results/LangGraphAgent-20261104.md](./evaluations/Results/LangGraphAgent-20261104.md) (**11/11 Pass**); Part 2 eval → [Results/LangGraphExternalTools-20261104.md](./evaluations/Results/LangGraphExternalTools-20261104.md) (**9/9 Pass**). Does not close MS7. |
| Coordinator knowledge base (RAG) | **Implemented** (PLAN-101–102) — Qdrant `healthcore_knowledge`, `/knowledge` UI, Recall@3 100%; eval → [Results/RAGKnowledgeBase-20261102.md](./evaluations/Results/RAGKnowledgeBase-20261102.md) (**17/17 Pass**). Does not close MS7. |
| Monthly revenue forecast | **Implemented** (PLAN-093–095) — Random Forest on official `healthcore_sales.csv`; eval → [Results/SalesForecast-20261026.md](./evaluations/Results/SalesForecast-20261026.md) (**9/9 Pass**). Does not close MS6. |
| Regression model evaluation | **Implemented** (PLAN-097–100) — yearly-lift forest, eval → [Results/RegressionModelEval-20261028.md](./evaluations/Results/RegressionModelEval-20261028.md) (**6/6 Pass**, well fitted, validation RMSE 131,697 ± 15,999 USD). Does not close MS6. |
| Milestone 2 `src/utils/` | Present + **integrated into backoffice UI** |
| Public site `uis/healthcore` | Done (rubric “website”) |
| MS5 containerization (`#infra-40`) | **Implemented** (PLAN-041) — Compose verified on host; browse runbook in CONTEXT (PLAN-042) |
| Backoffice | Done — welcome, `/ops`, `/hiring`, `/incidents`, `/suppliers`, **`/inventory`** |
| MS5 inventory backoffice | **Implemented** (PLAN-030, aligned PLAN-037) — consumes ORM API; eval → [MS5_Project_Eval](./evaluations/MS5_Project_Eval.md) (**8/8 Pass**) |
| Inventory ORM + dual DB | **Implemented first** (PLAN-034–037) — SQLModel/Supabase inventory, TinyDB auth; eval → [Results/InventoryORM-20260911.md](./evaluations/Results/InventoryORM-20260911.md) (**12/12 Pass**) |
| MS4 evaluation | **complete PASS** |
| FastAPI architecture proposal | In review (PLAN-006–009) |
| Incident File Analyzer | **Domain fixed** (PLAN-012); realigned to official syllabus CSV under PLAN-123 |
| Centralized Incident Manager | **Implemented** (PLAN-122–123) — seed + CRUD + summary + backoffice UI; eval → [Results/CentralizedIncidentManager-20261113.md](./evaluations/Results/CentralizedIncidentManager-20261113.md) (**22/22 Pass**). Does not close MS5. |
| Supplier Directory | **Domain fixed** (PLAN-016) — `monthly_rate`, `USA`/`UK` + `USD`/`GBP`, 15 seeds (McKesson, Epic); structure from PLAN-015 kept; eval → [Results/SupplierDirectory-20260819.md](./evaluations/Results/SupplierDirectory-20260819.md) |
| Auth (AUTH-01/02/03) | **Implemented** (PLAN-019, PLAN-020, PLAN-021) — [auth_master_framework_Context.md](../docs/Project_Contexts/auth_master_framework_Context.md). API JWT, protected routes, backoffice auth flows, and password recovery/change are in place. |
| Error handling skills | **Docs** (PLAN-023) — Cursor skills under `.cursor/skills/error-handling-*` |
| Error handling implementation | **Implemented** (PLAN-024–026) — eval → [Results/ErrorHandling-20260828.md](./evaluations/Results/ErrorHandling-20260828.md) |
| Unit testing | **Implemented** (PLAN-027) — [`TESTING.md`](../TESTING.md). Eval → [Results/UnitTesting-20260831.md](./evaluations/Results/UnitTesting-20260831.md) (**8/8 Pass**) |
| Backend serialization audit | **Implemented** (PLAN-053–054) — CONTEXT + audit + `response_model` gaps closed; eval → [Results/BackendSerialization-20260918.md](./evaluations/Results/BackendSerialization-20260918.md) (**6/6 Pass**) |
| Caching (lazy load + TTL) | **Implemented** (PLAN-055–056) — suppliers + inventory product lists; eval → [Results/Caching-20260921.md](./evaluations/Results/Caching-20260921.md) (**8/8 Pass**) |
| Telemetry plan | **Designed** (PLAN-060–061); eval **10/10 Pass** (PLAN-062); backoffice capture and stub receiver (PLAN-064) |
| Business performance pipeline | **Designed** (PLAN-075–076); design eval **12/12** (PLAN-077); **Part 2 implemented** (PLAN-078–079); resilience eval **14/14** (PLAN-080) |

## Today’s update (2026-09-16)

**Frontend performance eval (PLAN-052):** Rubric re-run **7/7 Pass**. Latest session file: [`docs/EVALUATION.md`](../docs/EVALUATION.md) (overwrites same-day). Lab screenshots: [`docs/lighthouse/`](../docs/lighthouse/).

**Frontend performance eval (PLAN-051):**

**Web performance skills (PLAN-050):** addyosmani `core-web-vitals` + `performance` and Cloudflare `web-perf` installed under `.cursor/skills/`, `.agents/skills/`, and `.claude/skills/`. HealthCore wrapper: `healthcore-web-performance`. Listed in `AGENTS.md`.

**Frontend performance report (PLAN-049):** Code corrections for login, home, and Operations Lighthouse work saved at [`docs/report.md`](../docs/report.md).

**Frontend performance audit (PLAN-048):** Before/after Lighthouse notes saved at [`docs/audit.md`](../docs/audit.md). After-score table is blank until a re-run.

**Operations label (PLAN-047):** User-facing “Milestone 2 ops” copy is now **Operations** (nav, `/ops` heading, home CTAs). URL remains `/ops`.

**Ops dashboard performance (PLAN-046):** `/ops` uses a server internal layout (nav not a client shell). Headline denial / no-show / CME numbers stay visible; long lists are in `<details>`. Re-run Lighthouse on http://localhost:3001/ops after a hard refresh.

**Backoffice home JS (PLAN-045):** Welcome page server-renders a slim Monday ops snapshot (same `src/utils` numbers) instead of client-loading the full ops panel. Geist webfont removed. `/ops` still has the full panel. Re-run Lighthouse on http://localhost:3001/ after a hard refresh.

**Backoffice home performance (PLAN-044):** Authenticated `/` no longer waits on “Loading session” to paint. `fetchAuthMe` still runs. Home defers Milestone 2 ops JS (`dynamic`, `ssr: false`); `/ops` still has the full panel. Nav prefetch off. Re-run Lighthouse on http://localhost:3001/ after login.

**Backoffice login performance (PLAN-043):** Public auth routes no longer wait on “Loading session”. Login heading is server-rendered; unused Geist Mono removed; chrome omitted on `/login`. Protected routes still use JWT + `/auth/me`. Re-run Lighthouse on http://localhost:3001/login after Next is Ready.

**Container browse runbook (PLAN-042):** Docs-only. [`CONTEXT-MS5-container.md`](../docs/Project_Contexts/CONTEXT-MS5-container.md) How to run now states: after containers are up, use a host browser on localhost 3000/3001/8001; Docker Desktop is not the website; `/health` JSON may look blank; troubleshooting for virtualization and `docker` not on PATH.

## Today’s update (2026-09-14)

**Development Compose implementation (PLAN-041):** Ticket `#infra-40` files shipped — `uis/Dockerfile` + `start.sh`, `services/Dockerfile` (`uv pip install --system "-r"` + uvicorn `--reload`), both `.dockerignore` files, root `docker-compose.yml` (`ui`/`api`, network `healthcore`), backoffice `/hc-api` rewrite to `http://api:8001`, gitignored root `.env`. Docker CLI was not installed here, so `docker compose up` was not run. Follow the runbook in [`CONTEXT-MS5-container.md`](../docs/Project_Contexts/CONTEXT-MS5-container.md).

**Container CONTEXT audit (PLAN-040):** Docs-only. Re-read `#infra-40` against [`CONTEXT-MS5-container.md`](../docs/Project_Contexts/CONTEXT-MS5-container.md). Tightened in/out of scope (no seed-on-boot, no extra Compose services, no new error UI). Replaced Alpine `wget` samples with `node fetch`. Added post-implementation runbook: Docker Desktop download → engine check → root `.env` → `docker compose up --build`. Docker files still not implemented.

**Development containerization CONTEXT (PLAN-039):** Docs-only. Implementing agents must follow [`docs/Project_Contexts/CONTEXT-MS5-container.md`](../docs/Project_Contexts/CONTEXT-MS5-container.md) for ticket `#infra-40`. One UI container (`uis/healthcore` on 3000 + `uis/backoffice` on 3001), FastAPI `--reload` as Compose service `api` on 8001, named network `healthcore`, root `.env`, `/hc-api` rewrite to `http://api:8001`. No Dockerfiles or `docker-compose.yml` in that stamp.

## Today’s update (2026-09-11)

**Runtime overlay (PLAN-038):** Root layout wraps AuthGuard in Suspense. Turbopack root pinned to the monorepo so `@hc` ops imports resolve. Pytest 46, Jest 18, `next build` pass.

**ORM-first alignment (PLAN-037):** Canonical order is dual-database API, then MS5 backoffice. Orders keep `user_uuid` in SQLModel; HTTP adds TinyDB `created_by` email for history. Both evals re-run: ORM **12/12**, MS5 UI **8/8**. Pytest 46, Jest 18.

**Inventory ORM eval re-run:** Rubric 12/12 Pass. Pytest 46, inventory 10, Jest 15. Live API: gloves/pads stock 12/80, outbound 9999 → 400 with no stock change, orders have `user_uuid` and `product_name`. Write-up: [Results/InventoryORM-20260911.md](./evaluations/Results/InventoryORM-20260911.md).

**Backoffice Issue overlay (PLAN-036):** Login and reset-password now wrap `useSearchParams` in `Suspense`. Order history rows use `${type}-${id}` so inbound and outbound ids do not collide. Lint/tsc pass.

**Inventory Table Editor labels (PLAN-035):** Postgres tables renamed to `medical_supply`, `inbound_order`, `outbound_order`. Orders store `product_name` and `sku`. Combined view `inventory_order`. Startup migration keeps seed rows if SQLModel had already created empty snake_case tables. Pytest 46.

**Inventory ORM dual-database implementation (PLAN-034):** TinyDB remains auth-only. Inventory uses SQLModel (`MedicalSupply`, inbound/outbound orders), computed `current_stock`, TinyDB `user_uuid`, routes under `/inventory/orders/*`. Pytest 45, Jest 15, lint/tsc pass. Eval 12/12 Pass — [Results/InventoryORM-20260911.md](./evaluations/Results/InventoryORM-20260911.md).

**Inventory ORM dual-database CONTEXT (PLAN-033):** Docs-only. Implementing agents must follow [`docs/Project_Contexts/CONTEXT-inventory-orm-dual-database.md`](../docs/Project_Contexts/CONTEXT-inventory-orm-dual-database.md). TinyDB stays for auth; Supabase/SQLModel for inventory; `current_stock` computed; `user_uuid` from TinyDB; routes under `/inventory/orders/*`.

## Today’s update (2026-09-09)

**Env ignore note + MS5 re-run (PLAN-032):** Project-level “never commit `.env` files” added to [`README.md`](../README.md) and [`AGENTS.md`](../AGENTS.md). Re-ran MS5: pytest 43, Jest 15, lint/tsc pass, live API and backoffice 200. Eval still **8/8 Pass**.

**MS5 inventory CONTEXT how to run (PLAN-031):** Docs-only. Expanded runbook in [`CONTEXT-MS5-inventory-backoffice.md`](../docs/Project_Contexts/CONTEXT-MS5-inventory-backoffice.md) (API seed + JWT, backoffice inventory URLs, tests, public site isolation).

**MS5 inventory implementation (PLAN-030):** TinyDB `/inventory` API plus four authenticated backoffice views. Central `inventory-api.ts`, outbound available-stock display, readable 400s. Pytest 43 passed; Jest 15 passed. Eval 8/8 Pass — [MS5_Project_Eval](./evaluations/MS5_Project_Eval.md).

**MS5 inventory CONTEXT eval + samples (PLAN-029):** Docs-only. Official eight-item rubric and sample JSON (products, inbound/outbound, 400 insufficient stock, empty arrays, 401) added to [`CONTEXT-MS5-inventory-backoffice.md`](../docs/Project_Contexts/CONTEXT-MS5-inventory-backoffice.md). No inventory UI code.

**MS5 inventory backoffice CONTEXT (PLAN-028):** Docs-only. Implementing agents must follow [`docs/Project_Contexts/CONTEXT-MS5-inventory-backoffice.md`](../docs/Project_Contexts/CONTEXT-MS5-inventory-backoffice.md). Four authenticated views (stock, inbound, outbound with available stock before submit, order history) reuse AUTH-02 JWT + `AuthGuard` from [`auth_master_framework_Context.md`](../docs/Project_Contexts/auth_master_framework_Context.md). No inventory UI or API code in this stamp.

## Today’s update (2026-08-31)

**Unit testing (PLAN-027):** Root `TESTING.md` with planned happy/edge/failure cases, FastAPI pytest in `services/api/tests/` (isolated TinyDB), Jest in `uis/backoffice/__tests__/`. Auth module 91% (≥70%), suppliers+incidents 81% (≥50%). No product bugs found.

**Unit testing evaluation:** Rubric 8/8 Pass — [Results/UnitTesting-20260831.md](./evaluations/Results/UnitTesting-20260831.md). `python -m uv run pytest` from repo root: 36 passed.

## Today’s update (2026-08-28)

**Error handling skills and context (PLAN-023):** Split ErrorHandling Requirement.txt into audit / frontend / backend / scripts Cursor skills plus shared policy and findings-taxonomy context. HealthCore repo notes kept (UI isolation, FastAPI paths, PHI-safe reporting, demo auth). No UI or API code changes.

**Error handling audit and plan (PLAN-024):** Full-repo audit against the eight taxonomy categories; sequenced implementation plan (API → UI → scripts).

**Error handling implementation (PLAN-025):** FastAPI structured handlers, sanitized backoffice three-state UI with retry/home/support, script `sys.exit(1)` on I/O failure. Evaluation 8/8 Pass (patterns). Lint/tsc skipped (`node_modules` missing).

**Error handling polish (PLAN-026):** Session-expired login banner, wrapped public auth fetch, hiring form CTAs/`finally`, mapped analysis errors, quieter API logs, CLI file-not-found without paths. Demo reset-link logs kept per PLAN-022.

## Today’s update (2026-08-26)

**Auth master framework CONTEXT (PLAN-017):** Docs-only. External implementing agents must follow [`docs/Project_Contexts/auth_master_framework_Context.md`](../docs/Project_Contexts/auth_master_framework_Context.md). Three sequential tasks (API, frontend flows, password restore) on one JWT + TinyDB identity contract. No auth code in this stamp.

## Today’s update (2026-08-27)

**Auth implementation task board (PLAN-018):** Added a planned implementation stamp covering AUTH-01, AUTH-02, and AUTH-03 sequencing, acceptance checklist, and guardrails from the locked auth context. This planning stamp was followed by AUTH-01 implementation in PLAN-019.

**AUTH-01 API implementation (PLAN-019):** Implemented JWT bearer auth in FastAPI with TinyDB users/profiles in `services/api/data/auth.json`, new `/auth`, `/users`, `/profiles` routers, owner/admin checks for user mutation, and token protection on all six supplier routes plus both incident routes. `GET /health` remains public.

**AUTH-02 frontend implementation (PLAN-020):** Added backoffice `/login`, `/register`, and `/account/profile` flows with localStorage token storage, client auth guard, bearer headers on supplier/incident requests, centralized 401 logout redirect, and navigation logout control.

**AUTH-03 password implementation (PLAN-021):** Added `/auth/forgot-password`, `/auth/reset-password`, and `/auth/change-password` plus backoffice `/forgot-password`, `/reset-password`, and `/account/change-password` pages. Reset tokens are hashed in TinyDB and invalidated via expiry + one-time use.

**Auth demo mode no realtime email (PLAN-022):** Disabled outbound provider communication for forgot-password in demo runs and removed provider keys from `.env.example`. Reset links are now logged locally for demo verification while keeping generic 200 responses.

### Prior (2026-08-19)

**Supplier Directory domain fix (PLAN-016):** Teacher rejected custom `contract_rate` / `US` / six synthetic vendors. API + backoffice now use official `monthly_rate`, currency pairing, `USA`/`UK`, and 15 seeded suppliers. Routes, filters, and patches unchanged. Prior eval [SupplierDirectory-20260810.md](./evaluations/Results/SupplierDirectory-20260810.md) not rewritten.

### Prior (2026-08-10)

**Supplier Directory implementation (PLAN-015):** FastAPI TinyDB suppliers CRUD/patches, `seed.py`, backoffice `/suppliers`. Structure kept.

### Prior (2026-08-07)

**Incident File Analyzer domain fix (PLAN-012):** HealthCore schema + sample metrics. Eval → [Results/IncidentFileAnalyzer-20260807.md](./evaluations/Results/IncidentFileAnalyzer-20260807.md).

## Run

```bash
# API (incidents + suppliers + inventory)
cd services/api && python -m pip install -r requirements.txt
# Set DATABASE_URL (Supabase pooler) and JWT_SECRET_KEY in .env — do not commit
python seed.py
python -m uvicorn app.main:app --reload --port 8001

# UIs
cd uis/healthcore && npm run dev    # http://localhost:3000
cd uis/backoffice && npm run dev    # http://localhost:3001  (/suppliers, /incidents, /inventory → API :8001)

# Tests — see TESTING.md
cd services/api && python -m pip install -r requirements-dev.txt && python -m pytest
cd uis/backoffice && npm test
```
