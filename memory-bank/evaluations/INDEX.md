# HealthCore milestone evaluation index

Ordered registry of milestone project evaluations.

Format per line:

`milestone | title | date | status | path`

---

## Registry

MS4 | Milestone 4 Project Evaluation | 2026-07-22 | complete | [MS4_Project_Eval.md](./MS4_Project_Eval.md)

MS5 | Milestone 5 Project Evaluation | 2026-09-09 | complete | [MS5_Project_Eval.md](./MS5_Project_Eval.md)

## Task results (`Results/`)

Task-level rubric evaluations (not full milestone closes). Format:

`task | title | date | status | score | path`

---

IncidentFileAnalyzer | Company Incident File Analyzer | 2026-08-05 | complete | 14/14 Pass | [Results/IncidentFileAnalyzer.md](./Results/IncidentFileAnalyzer.md)

IncidentFileAnalyzer (main) | Company Incident File Analyzer — main re-eval | 2026-08-05 | complete | 14/14 Pass | [Results/IncidentFileAnalyzer-main.md](./Results/IncidentFileAnalyzer-main.md)

IncidentFileAnalyzer (20260807) | Company Incident File Analyzer — HealthCore domain fix | 2026-08-07 | complete | 14/14 Pass | [Results/IncidentFileAnalyzer-20260807.md](./Results/IncidentFileAnalyzer-20260807.md)

SupplierDirectory (20260819) | Company Supplier Directory — official CONTEXT domain fix | 2026-08-19 | complete | domain Pass | [Results/SupplierDirectory-20260819.md](./Results/SupplierDirectory-20260819.md)

ErrorHandling (20260828) | Error handling patterns (frontend / backend / scripts) | 2026-08-28 | complete | 8/8 Pass | [Results/ErrorHandling-20260828.md](./Results/ErrorHandling-20260828.md)

UnitTesting (20260831) | Unit testing (pytest auth + Jest utilities) | 2026-08-31 | complete | 8/8 Pass | [Results/UnitTesting-20260831.md](./Results/UnitTesting-20260831.md)

InventoryORM (20260911) | Inventory ORM dual database (TinyDB auth + SQLModel) | 2026-09-11 | complete | 12/12 Pass | [Results/InventoryORM-20260911.md](./Results/InventoryORM-20260911.md)

FrontendPerformance (20260916) | Frontend performance assignment rubric | 2026-09-16 | complete | 7/7 Pass | [../../docs/EVALUATION.md](../../docs/EVALUATION.md)

BackendSerialization (20260918) | Backend serialization audit (`response_model` / auth email) | 2026-09-18 | complete | 6/6 Pass | [Results/BackendSerialization-20260918.md](./Results/BackendSerialization-20260918.md)

Caching (20260921) | Performance optimisation caching (lazy load / useMemo / TTL) | 2026-09-21 | complete | 8/8 Pass (re-run) | [Results/Caching-20260921.md](./Results/Caching-20260921.md)

TelemetryPlan (20260923) | Telemetry plan (catalogue, envelope, stream vs batch) | 2026-09-23 | complete | 10/10 Pass | [Results/TelemetryPlan-20260923.md](./Results/TelemetryPlan-20260923.md)

TelemetryCapture (20260925) | Telemetry frontend capture (stub, track, instrumentation) | 2026-09-25 | complete | 12/12 Pass | [Results/TelemetryCapture-20260925.md](./Results/TelemetryCapture-20260925.md)

TelemetryStorage (20260928) | Telemetry storage (Supabase bulk persist, per-event validate) | 2026-09-28 | complete | 8/8 Pass | [Results/TelemetryStorage-20260928.md](./Results/TelemetryStorage-20260928.md)

TelemetryReport (20260930) | Telemetry technical report (Pandas metrics, cached endpoint) | 2026-09-30 | complete | 10/10 Pass | [Results/TelemetryReport-20260930.md](./Results/TelemetryReport-20260930.md)

PipelineDesign (20261005) | Business performance pipeline design (monthly clinic supply pack) | 2026-10-05 | complete | 12/12 Pass | [Results/PipelineDesign-20261005.md](./Results/PipelineDesign-20261005.md)

PipelineResilience (20261007) | Business performance pipeline resilience (Prefect Part 2) | 2026-10-07 | complete | 14/14 Pass | [Results/PipelineResilience-20261007.md](./Results/PipelineResilience-20261007.md)

PipelineSubflowsTests (20261009) | Business performance pipeline subflows, tests, and dashboard (Part 3) | 2026-10-09 | complete | 12/12 Pass | [Results/PipelineSubflowsTests-20261009.md](./Results/PipelineSubflowsTests-20261009.md)

BackgroundProcesses (20261014) | Nightly telemetry export (`job_runs`, cron, CSV backup) | 2026-10-14 | complete | 10/10 Pass (re-run) | [Results/BackgroundProcesses-20261014.md](./Results/BackgroundProcesses-20261014.md)

SalesForecast (20261026) | Monthly consolidated revenue forecast (Random Forest, 8/2 split) | 2026-10-26 | complete | 9/9 Pass | [Results/SalesForecast-20261026.md](./Results/SalesForecast-20261026.md)

RegressionModelEval (20261028) | Yearly-lift revenue forest (time-series CV and learning curve) | 2026-10-28 | complete | 6/6 Pass | [Results/RegressionModelEval-20261028.md](./Results/RegressionModelEval-20261028.md)

RAGKnowledgeBase (20261102) | Coordinator knowledge base RAG (Qdrant, `/knowledge/query`, Recall@3) | 2026-11-02 | complete | 17/17 Pass | [Results/RAGKnowledgeBase-20261102.md](./Results/RAGKnowledgeBase-20261102.md)

LangGraphAgent (20261104) | Coordinator knowledge agent on LangGraph (graph, checkpoints, trace evals, `/agent/query`) | 2026-11-04 | complete | 11/11 Pass (live trace) | [Results/LangGraphAgent-20261104.md](./Results/LangGraphAgent-20261104.md)

LangGraphExternalTools (20261104) | Coordinator agent external tools (ticket + inventory, routing, fallback, live trace) | 2026-11-04 | complete | 9/9 Pass (live trace) | [Results/LangGraphExternalTools-20261104.md](./Results/LangGraphExternalTools-20261104.md)

MCPServer (20261106) | MCP server for incidents and inventory (OAuth, agent client) | 2026-11-06 | recorded | 8 Pass, 1 Not run | [Results/MCPServer-20261106.md](./Results/MCPServer-20261106.md)

AgentMemory (20261109) | Agent memory and self-improvement, part 1 (proposal, confirmation, consolidation) | 2026-11-09 | complete | 11/11 Pass | [Results/AgentMemory-20261109.md](./Results/AgentMemory-20261109.md)

HarnessGuardrails (20261113) | Agent harness and guardrails, part 2 (input/output/security, PHI-on-output, summary) | 2026-11-13 | complete | 9/9 Pass | [Results/HarnessGuardrails-20261113.md](./Results/HarnessGuardrails-20261113.md)

CentralizedIncidentManager (20261113) | Centralized incident manager (model, seed, CRUD, summary, backoffice) | 2026-11-13 | complete | 22/22 Pass | [Results/CentralizedIncidentManager-20261113.md](./Results/CentralizedIncidentManager-20261113.md)

RfpIntake (20261116) | Agentic RFP intake and routing, part 1 (upload, classify, department split) | 2026-11-16 | complete | 12/12 Pass | [Results/RfpIntake-20261116.md](./Results/RfpIntake-20261116.md)

RfpResponse (20261118) | Agentic RFP response generation, part 2 (department drafts, parallel evaluation, iteration limit) | 2026-11-18 | complete | 9/9 Pass | [Results/RfpResponse-20261118.md](./Results/RfpResponse-20261118.md)

RfpApproval (20261203) | Agentic RFP approval and completion, part 3 (per-department interrupt, arbitration, final document) | 2026-12-03 | complete | 12/12 Pass | [Results/RfpApproval-20261203.md](./Results/RfpApproval-20261203.md)

SseNotifications (20261203) | SSE notifications, part 1 (RFP ticket stream, optional location threshold alert) | 2026-12-03 | complete | 6/6 Pass | [Results/SseNotifications-20261203.md](./Results/SseNotifications-20261203.md)

SseNotifications WebSocket (20261203) | WebSocket compliance chat, part 2 (token stream, interrupt, reconnect) | 2026-12-03 | complete | 7/7 Pass | [Results/SseNotifications-20261203-websocket.md](./Results/SseNotifications-20261203-websocket.md)

OwaspTop10 (20261203) | Web vulnerability audit and remediation (OWASP Top 10) | 2026-12-03 | complete | 6/6 Pass | [Results/OwaspTop10-20261203.md](./Results/OwaspTop10-20261203.md)

NistSecurityPractices (20261203) | NIST security practices for AI integration (inventory, injection, rate limit, confirmation) | 2026-12-03 | complete | 8/8 Pass | [Results/NistSecurityPractices-20261203.md](./Results/NistSecurityPractices-20261203.md)
