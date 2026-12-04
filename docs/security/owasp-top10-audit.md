# HealthCore OWASP Top 10 audit

**Date:** 2026-12-03  
**Standard:** OWASP Top 10 2021 (the categories named in the HealthCore cybersecurity briefing)  
**Challenge:** [`docs/Project_Contexts/MS10-owasp-top10-audit.md`](../Project_Contexts/MS10-owasp-top10-audit.md)  
**Briefing:** [`docs/Project_Contexts/healthcore-cyber-BRIEFING.md`](../Project_Contexts/healthcore-cyber-BRIEFING.md)

HIPAA and UK GDPR stay separate. A US breach notice may take up to 60 days. A UK breach must be notified to the ICO within 72 hours. This audit does not store clinical content. Evidence uses synthetic IDs such as `INC-0042` and `SKU-1`.

## Scope

| Lane | What was reviewed |
|------|-------------------|
| Backend | FastAPI in `services/api`, Compose services, host baseline in `deploy/hardening` |
| Frontend | Public site `uis/healthcore` and staff site `uis/backoffice` |
| Agentic system | Compliance assistant in `services/knowledge_agent` (RAG, tools, guardrails, chat). Reviewed on its own, not assumed safe because the API has JWT. |

Briefing inventory against this repository:

| Component | In this repository |
|-----------|--------------------|
| Clinical documentation assistant | No SOAP or note generator. Category findings that need one are "does not apply", with that evidence. |
| Automated referral workflow | No component sends a referral or a patient notice. Incident category labels are data, not an outbound workflow. |
| RAG over protocols | `data/pipelines/rag.py`, used by the compliance assistant. |
| Compliance agent | `services/knowledge_agent`, `POST /agent/query`, `WS /agent/chat/ws`. |
| Access audit log | Operational telemetry. It is not a patient-record access log. `patient_id` is dropped from incident records (`services/api/app/incidents_store.py`). |
| Clinical KPI dashboard | Backoffice `/telemetry` and authenticated SSE `kpi_threshold_alert` on `/rfp/notifications/stream`. |
| Staff frontend | `uis/backoffice`. Public site `uis/healthcore` has no API client. |

## Server baseline

The Linux host baseline is in [`deploy/hardening`](../../deploy/hardening). This Windows workstation was not changed: it is not the HealthCore server, and `useradd` / `ufw` / `sshd` were not run here. The files and `services/api/tests/test_owasp_controls.py` are the reproducible check.

| Control | Rule | Evidence |
|---------|------|----------|
| No direct root SSH | `PermitRootLogin no`, `AllowUsers healthcore-ops`, passwords off | `deploy/hardening/sshd-healthcore.conf` |
| Operational user | `healthcore-ops` via `useradd`. Restart rights are two `systemctl` commands, not a root shell. | `deploy/hardening/create-ops-user.sh` |
| Folder split | Code `/opt/healthcore/app` `0755`. Logs `/var/log/healthcore` `0750`. Secrets `/etc/healthcore` `0750` root:`healthcore-ops`, files `0640`. | `deploy/hardening/permissions.sh` |
| Firewall | Default deny incoming. Allow `22`, `80`, `443` only. Deny `6379`, `6333`, `5555`, `8001`, `3000`, `3001`. | `deploy/hardening/firewall.ufw.sh` |
| Compose listeners | Redis, Qdrant, Flower, API, and both Next apps publish on `127.0.0.1` only. | `docker-compose.yml` |
| Container user | Both images end with `USER healthcore`. | `services/Dockerfile`, `uis/Dockerfile` |
| Flower | `FLOWER_UNAUTHENTICATED_API` is `false`. `services/flower_guard.py` exits unless `FLOWER_BASIC_AUTH` is `user:password`. The password is not printed and is not committed. | `services/flower_guard.py` |

HTTPS for clinics is the edge on port 443. Direct API and dashboard ports are denied on the network and bound to loopback in Compose.

## Critical findings and fixes

| ID | Category | Before | After | Evidence |
|----|----------|--------|-------|----------|
| C1 | A01 | `GET /telemetry/report` and operational `POST /telemetry/events` had no token. Anyone could read login-failure rates or store order events. | The report requires a staff JWT. Anonymous clients may send only pre-login events (`login_failed`, public auth `section_viewed`, and the other names in `_ANONYMOUS_EVENT_TYPES`). | `services/api/app/routers/telemetry.py` lines 31–53 and 91–98 and 139. Tests `test_anonymous_operational_telemetry_is_rejected`, `test_telemetry_report_requires_a_staff_token`. |
| C2 | A01 | Any signed-in user could list every staff account and read another account. | List is admin-only. A user can read their own row. Another user's row is 403. | `services/api/app/routers/users.py` lines 48–57. Test `test_staff_cannot_list_or_read_other_users`. |
| C3 | A01 | The compliance agent called ticket and inventory tools with a service account for every staff role. | A staff session with role `user` gets `forbidden` and the tool function is not called. `manager` and `admin` may call the tools. Policy answers stay open to every signed-in role. | `services/knowledge_agent/tools/access.py`. Nodes at lines 144 and 160. Router sets the role at `services/api/app/routers/agent.py` line 83. Tests `test_desk_role_does_not_call_tools` and `test_desk_user_cannot_open_incident_tools`. |
| C4 | A05 | Compose published Redis, Qdrant, and Flower on all interfaces. Flower set `FLOWER_UNAUTHENTICATED_API` to true. Images ran as root. `/docs` and `/openapi.json` were on by default. | Loopback binds, Flower auth required, `USER healthcore`, docs off unless `HEALTHCORE_EXPOSE_DOCS=1`. Security headers on the API and both Next apps. | `test_compose_binds_data_and_admin_ports_to_loopback`, `test_flower_refuses_to_start_without_basic_auth`, `test_interactive_docs_are_off`, `test_security_headers_on_health`. |

Pytest for these checks: `services/api/tests/test_owasp_controls.py`, `services/api/tests/test_telemetry.py`, `services/api/tests/test_agent.py`, and `tests/pipelines/test_agent_tool_access.py`. Combined with chat, tool, and graph tests: **36 passed** on the OWASP file set, then **71 passed** on chat, tools, and graph.

## Category findings

Each category is a finding for the backend, the frontend, and the agent. "Applies" means the class of issue can exist in that lane. A critical row is one of C1–C4 and is fixed above.

### A01 Broken Access Control

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Fixed C1 and C2. Supplier, inventory, incident, RFP, reporting, and agent routes use `get_current_user`. `GET /health` and `GET /telemetry/events` (HTML explanation only) stay public. Registration `POST /users` stays open and always creates role `user`. | `services/api/app/deps/auth.py`, `services/api/app/routers/users.py` |
| Frontend | Applies. The telemetry report now sends the staff bearer and shows a sign-in error when the token is missing. Other staff calls go through `authedFetch`. The public site has no API fetch. | `uis/backoffice/app/(internal)/telemetry/page.tsx`, `uis/backoffice/lib/authed-fetch.ts` |
| Agent | Applies. Fixed C3. There is no clinic id on the staff row, so a manager can still read tickets for every branch. Tools stay read-only. `patient_id` is not in the ticket tool contract. | `services/knowledge_agent/tools/access.py`, `services/knowledge_agent/tools/session.py` line 114 |

### A02 Cryptographic Failures

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Passwords are bcrypt. JWT is HS256 with the algorithm pinned. Reset tokens are stored as SHA-256. Secrets load from the environment. `enc:v1:` values decrypt with the JWT secret. No critical plaintext secret was found in tracked code. | `services/api/app/core/security.py` lines 16 and 39, `services/api/app/core/config.py` |
| Frontend | Applies. The access token stays in `localStorage`. That is visible to script on the staff origin. No critical change in this pass: moving it to an httpOnly cookie would rewrite the auth contract. | `uis/backoffice/lib/auth-storage.ts` (token key used by `telemetry.ts`) |
| Agent | Applies. Tool and model credentials come from the environment (`AGENT_SERVICE_EMAIL`, `AGENT_SERVICE_PASSWORD`, MCP client secret). They are not hard-coded. Error traces record the exception type, not the secret or a patient identifier. | `services/knowledge_agent/tools/session.py` lines 43–48 |

Residual, not marked critical: demo forgot-password still writes the reset link to the API log. That behavior is locked by PLAN-022 and was not changed.

### A03 Injection

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Request bodies are Pydantic models. Telemetry report SQL is parameterized in the analysis module. `text(f'...')` in `services/api/app/database.py` uses fixed table names during startup migration, not request input. No critical injection found. | `services/api/app/database.py` |
| Frontend | Applies. React text binding is used. No `dangerouslySetInnerHTML` in `uis/healthcore` or `uis/backoffice`. | Repository search of those apps |
| Agent | Applies. Retrieved and tool text is stripped of instruction lines before it is shown to the model. Staff input is classified before the planner runs. | `services/knowledge_agent/guardrails/external.py` line 23, `services/knowledge_agent/guardrails/input.py` line 124 |

### A04 Insecure Design

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. RFP upload rejects a non-PDF. Incident upload does not keep `patient_id`. Irreversible clinical actions in the briefing (sending a note, notifying a patient, sharing a history) have no implementation, so there is no auto-send path to gate. | `services/api/app/routers/rfp.py` lines 34 and 190, `services/api/app/incidents_store.py` |
| Frontend | Applies. Public and staff apps do not share a layout. Hiring and telemetry stay on the staff app. | `uis/healthcore`, `uis/backoffice` |
| Agent | Applies. Tools are GET-only. A non-GET other than login raises `ReadOnlyViolation`. Memory proposals wait for a person. The agent does not sign a note or notify a patient. | `services/knowledge_agent/tools/session.py` line 23 |

### A05 Security Misconfiguration

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Fixed C4. CORS allows only the staff dev origins `localhost:3001` and `127.0.0.1:3001`. | `services/api/app/main.py` lines 66–76 and 110, `docker-compose.yml` |
| Frontend | Applies. Both apps send `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and a locked-down `Permissions-Policy`. `poweredByHeader` is false. | `uis/backoffice/next.config.ts`, `uis/healthcore/next.config.ts` |
| Agent | Applies. The process user in the image is `healthcore`, not root. Tool credentials are absent until the environment sets them, and a missing login becomes `auth_failed` rather than an anonymous read. | `services/Dockerfile` |

### A06 Vulnerable and Outdated Components

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Images are pinned (`python:3.12-slim-bookworm`, `redis:7-alpine`, `qdrant/qdrant:v1.15.4`, `node:22-alpine`). A CVE scanner was not run in this session. No critical advisory was confirmed. | `services/Dockerfile`, `docker-compose.yml` |
| Frontend | Applies. `uis/backoffice/node_modules` is not installed here, so `npm audit` was not run. | Package manifests under `uis/` |
| Agent | Applies. The agent uses the API image and the Python requirements file. Same limit: no scanner run. | `services/api/requirements.txt` |

### A07 Identification and Authentication Failures

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Login checks the bcrypt hash and `is_active`. Tokens expire. Forgot-password returns the same message whether or not the address exists. Passwords are at least 8 characters. Not a critical gap. | `services/api/app/routers/auth.py`, `services/api/app/models/users.py` |
| Frontend | Applies. Missing or rejected tokens redirect to `/login`. The chat socket closes with 1008 when the token is missing. | `uis/backoffice/lib/authed-fetch.ts`, `services/api/app/routers/agent.py` websocket handler |
| Agent | Applies. The service account is a separate login. A staff JWT is still required before the graph runs. A desk role cannot borrow that account for tools (C3). | `services/api/app/routers/agent.py` line 83 |

### A08 Software and Data Integrity Failures

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. There is no auto-update endpoint. RFP bytes are rejected unless they are a PDF. Celery retries failed jobs into a dead-letter table from the earlier queue work. No critical unsigned-callback path found. | `services/api/app/routers/rfp.py` |
| Frontend | Applies. Dependencies install from the lockfiles in the UI image (`npm ci`). No integrity bypass found in app code. | `uis/Dockerfile` |
| Agent | Applies. Retrieved text is untrusted data inside a delimited block, not a system instruction. | `services/knowledge_agent/guardrails/external.py` |

### A09 Security Logging and Monitoring Failures

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Applies. Request logs are method, path, status, and duration. The query string and the bearer are not logged. Unhandled errors log the exception type. Telemetry stores allowlisted operational events. | `services/api/app/main.py` timing middleware |
| Frontend | Applies. `track()` sends allowlisted properties. The report page does not print a stack trace. | `uis/backoffice/lib/telemetry.ts` |
| Agent | Applies. Tool logs record status and latency. Output guardrails block PHI on the way out. Guardrail counts are available at `GET /agent/guardrails/summary` for a signed-in user. | `services/knowledge_agent/guardrails/output.py` line 38 |

### A10 Server-Side Request Forgery

| Lane | Finding | Evidence |
|------|---------|----------|
| Backend | Does not apply as an exploitable finding. Outbound calls use configured hosts (database, Redis, model provider). No route takes a URL from the client and fetches it. | Routers under `services/api/app/routers` |
| Frontend | Does not apply. The browser calls same-origin `/hc-api` or the configured API base. It does not ask the server to fetch an arbitrary URL. | `uis/backoffice/lib/authed-fetch.ts` |
| Agent | Applies, and the control holds. Inventory and ticket hosts come from the environment. The session rejects every method except GET, plus the login POST. User text is not a URL. | `services/knowledge_agent/tools/session.py` lines 20, 48, and 114 |

## Residuals (not marked critical)

1. Redis and Qdrant still have no password or API key. They are reachable on the Docker network and on `127.0.0.1` only.
2. Staff records have no clinic id, so a manager's ticket tool is not limited to one clinic.
3. The access token remains in `localStorage`.
4. The demo reset link is still written to the API log (PLAN-022).
5. Dependency CVE scanning was not run.
6. The host firewall and `sshd` drop-in are the server definition. They were not installed on this Windows workstation.

## How to re-check

```bash
python -m pytest services/api/tests/test_owasp_controls.py services/api/tests/test_telemetry.py services/api/tests/test_agent.py tests/pipelines/test_agent_tool_access.py -q
```

On the Linux host, after the scripts are applied:

```bash
sshd -T | awk '/^permitrootlogin /{print}'
id -u healthcore-ops
ufw status verbose
```
