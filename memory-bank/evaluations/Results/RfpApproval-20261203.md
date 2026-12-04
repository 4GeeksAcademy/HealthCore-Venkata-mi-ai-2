# Agentic RFP Approval and Completion (Part 3) — Evaluation

**Date:** 2026-12-03  
**Rubric:** MS9 Agentic RFP Workflow, Part 3 — "What We Will Evaluate" (12 checks)  
**Implementation as of:** [HC-MS9-PLAN-132](../../plans/HC-MS9-PLAN-132-20261203-rfp-approval-impl.md)  
**Plan:** [HC-MS9-PLAN-131](../../plans/HC-MS9-PLAN-131-20261203-rfp-approval-plan.md)  
**Overall: 12/12 Pass.** This file does not close MS9.

| Doc | Path |
|-----|------|
| Challenge | [`docs/Project_Contexts/MS9-Part3-Agentic-RFP-approval-completion.md`](../../../docs/Project_Contexts/MS9-Part3-Agentic-RFP-approval-completion.md) |
| Company briefing | [`docs/Project_Contexts/healthcore-rfp-BRIEFING.md`](../../../docs/Project_Contexts/healthcore-rfp-BRIEFING.md) |
| Part 3 handoff | [`data/pipelines/rfp_approval/HANDOFF.md`](../../../data/pipelines/rfp_approval/HANDOFF.md) |
| Graph | [`data/pipelines/rfp_approval/`](../../../data/pipelines/rfp_approval/) |
| API | [`services/api/app/routers/rfp.py`](../../../services/api/app/routers/rfp.py) |
| Backoffice | [`uis/backoffice/app/(internal)/rfp/page.tsx`](../../../uis/backoffice/app/(internal)/rfp/page.tsx) |
| Fixture CLI | [`scripts/complete_rfp_approval.py`](../../../scripts/complete_rfp_approval.py) |
| Evidence tests | [`tests/pipelines/test_rfp_approval.py`](../../../tests/pipelines/test_rfp_approval.py) |

Saved after human approval on 2026-12-03. Same-day re-evals overwrite this file only.

## Method

- Dedicated graphs `healthcore_rfp_approval` and `healthcore_rfp_approval_branch` under `data/pipelines/rfp_approval/`. The existing FastAPI app gains `POST /rfp/tickets/{id}/approval` and `POST /rfp/tickets/{id}/approval/{department_id}` (both 202). The Part 1 and Part 2 graphs are unchanged.
- Parent checkpoint thread `rfp-{ticket_id}`. Department thread `rfp-{ticket_id}:{department_id}`. Resume sends `Command` to that department thread only.
- Approvers are Tom Callahan (`revenue`), Dr. Marcus Reid (`clinical`), and Claire Whitfield (`compliance`).
- Arbitration reads structured facts. `phi-detected` and `baa-dpa-mismatch` resolve as Claire Whitfield. `capacity-vs-population` resolves as Tom Callahan, and only when patient information is clear.
- `pytest tests/pipelines/test_rfp_approval.py`: **13 passed** (re-run the same day: **13 passed in 4.26s**). Part 1 and Part 2 RFP pipeline tests: **13 passed**. `services/api/tests/test_rfp.py`: **9 passed**.
- `python scripts/complete_rfp_approval.py` printed a `done` proposal for Meridian Manufacturing in USD.
- This run used the SQLModel test engine (SQLite) and a SQLite checkpointer. The backoffice page was not clicked through. `node_modules` is not installed, so eslint and `tsc` were not run.
- `.env` was not part of the evidence. The human commits.

## Rubric

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | The flow pauses before each department's approval and persists its state | Pass | `await_decision` calls `interrupt`. The branch stays on that checkpoint until `Command(resume=...)`. `test_interrupt_resume_does_not_restart_the_parent`. |
| 2 | The pause affects only that department's branch | Pass | Approving clinical on ticket `alpha` leaves revenue interrupted. Ticket `beta` is unchanged. `test_approve_clinical_while_revenue_stays_interrupted`. |
| 3 | Resume continues from the interruption | Pass | After a resume, `load_handoff` has still run once. |
| 4 | `thread_id` is namespaced by ticket and department | Pass | `rfp-{ticket_id}` and `rfp-{ticket_id}:{department_id}`. Two tickets do not share a checkpoint. |
| 5 | The iteration limit is in the code and enforced | Pass | `DEFAULT_APPROVAL_ITERATIONS` is 2. A third change request does not call the generator. The section becomes `changes_exhausted`. No document is stored. |
| 6 | Arbitration uses the briefing triggers and the named arbiters | Pass | `phi-detected` and `baa-dpa-mismatch` name Claire Whitfield. `capacity-vs-population` names Tom Callahan and is not applied while patient information is blocking. No model call. The graph does not read the briefing file. The restored briefing still names those owners and still requires no patient data, a US BAA or a UK DPA, currency from `client_country`, and mandatory compliance approval. |
| 7 | Every node logs agent, input, output, and timestamp | Pass | `approval_trace` on the ticket. The resume test checks all four fields. |
| 8 | The final document is built only after every approval | Pass | `final_document` stays empty after one or two approvals. It appears after the third. Currency follows `client_country`. |
| 9 | Status is `waiting_for_approval`, then `done` | Pass | The trail ends with those two statuses. The document row is `rfp_final_document`. |
| 10 | A reproducible path drives simulated approvals | Pass | `scripts/complete_rfp_approval.py` and `test_fixture_runs_part1_state_through_the_final_document`. |
| 11 | A ticket can be followed from Part 1 state through Part 3 | Pass | The fixture saves a Part 1 handoff, runs the Part 2 graph, then simulated sign-off. Client, currency, owners, and the Part 1 conflict note stay on the ticket. |
| 12 | Unit tests cover interrupt, resume, the limit, arbitration, and parallel approval | Pass | `tests/pipelines/test_rfp_approval.py`, 13 passed. Re-run after the briefing restore: 13 passed in 4.26s. |

## Example kept with this save

Meridian Manufacturing, US, covered population 800. The fixture script status is `done`. The proposal is in USD. Tom Callahan, Dr. Marcus Reid, and Claire Whitfield each have a signed section. The compliance section includes a Business Associate Agreement. The text has no patient name.

## Noted limits (accepted in this save)

1. The joined path starts from a saved Part 1 ticket, then runs Part 2 and Part 3. This session did not upload `healthcore-request-1.pdf` again. Part 1 upload and classification remain the 2026-11-16 intake eval.
2. The backoffice `/rfp` page was not clicked through. `node_modules` is not installed, so eslint and `tsc` were not run.
3. `reject` uses the same generator loop as `request_changes`. The tests assert `request_changes`.
4. A Part 2 ticket that is `needs_human_review` only because the draft limit was hit, with no patient-information hold, was not approved through to `done` in this run.
5. A Part 1 field disagreement stays on the ticket. It stops the document when it matches `phi-detected`, `baa-dpa-mismatch`, or `capacity-vs-population`.

## Re-check after restoring the briefing

`docs/Project_Contexts/healthcore-rfp-BRIEFING.md` matches the last commit. No file under `data/pipelines/rfp_approval/`, the API router, the approval tests, the fixture script, or the backoffice RFP page was edited for this re-check. Score remains **12/12 Pass**.

## Agent instructions

1. Canonical eval: this file. Official rubric score: **12/12 Pass**.
2. Same-day re-evals overwrite this file only. Do not append a second `RfpApproval-20261203` file.
3. Do not treat this as an MS9 milestone close.
4. Do not rewrite PLAN-131 or PLAN-132.
5. The human commits. Do not commit on their behalf. Do not commit `.env`, checkpoint files under `data/state/rfp_approval/`, or `data/raw/rfp/` uploads.
