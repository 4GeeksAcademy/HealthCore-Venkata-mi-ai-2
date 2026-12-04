---
stamp: HC-MS9-PLAN-131
sequence: 131
milestone: MS9
date: 2026-12-03
title: Agentic RFP Approval and Completion Plan
status: planned
phase: planning
summary: >
  Part 3 plan for HealthCore proposal sign-off. A new graph pauses each
  department on its own checkpoint thread, resumes that thread only, and
  writes the final document after Tom Callahan, Dr. Marcus Reid, and Claire
  Whitfield have all approved. Arbitration uses the briefing triggers and
  named arbiters. The evaluation file stays unsaved until the human approves
  the chat result.
related_paths:
  - docs/Project_Contexts/MS9-Part3-Agentic-RFP-approval-completion.md
  - docs/Project_Contexts/healthcore-rfp-BRIEFING.md
  - data/pipelines/rfp_approval/
  - data/pipelines/rfp_response/HANDOFF.md
  - services/api/app/routers/rfp.py
  - scripts/complete_rfp_approval.py
  - tests/pipelines/test_rfp_approval.py
  - uis/backoffice/app/(internal)/rfp/page.tsx
do_not_repeat:
  - Add approval nodes to the knowledge-agent graph, the Part 1 intake graph, or the Part 2 response graph
  - Set waiting_for_approval or done from Part 1 or Part 2
  - Let an LLM vote on phi-detected, baa-dpa-mismatch, or capacity-vs-population
  - Invent an approver above the three briefing owners
  - Share one checkpoint thread across tickets or departments
  - Generate the final document before every active department is approved
  - Store or show an unredacted patient name or diagnosis
  - Save the Part 3 evaluation Results file before the human approves the chat result
  - Rewrite PLAN-125 through PLAN-130
  - Commit data/state/rfp_approval checkpoints, data/raw/rfp uploads, or .env files
  - Close MS9 from this stamp
---

# HC-MS9-PLAN-131 — Agentic RFP Approval and Completion Plan

Implements the Part 3 ticket in [`docs/Project_Contexts/MS9-Part3-Agentic-RFP-approval-completion.md`](../../docs/Project_Contexts/MS9-Part3-Agentic-RFP-approval-completion.md). Company rules are sections 6 and 7 of [`docs/Project_Contexts/healthcore-rfp-BRIEFING.md`](../../docs/Project_Contexts/healthcore-rfp-BRIEFING.md).

## Problem

Part 2 leaves an evaluation-closed ticket with a draft and an `EvaluationResult` for revenue, clinical, and compliance. Nobody has signed it, and Sales does not yet have one proposal document. Part 3 is the human sign-off and the document.

## Locked decisions

| Decision | Choice |
|----------|--------|
| Entry | `handoff_json.evaluation_closed` is true and status is `under_evaluation` or `needs_human_review`. Part 2 does not set `waiting_for_approval`. |
| Graph | New LangGraph `healthcore_rfp_approval` plus one branch graph `healthcore_rfp_approval_branch`. Do not extend the intake graph, the response graph, or `services/knowledge_agent`. |
| Checkpointer | SQLite `SqliteSaver` under `RFP_APPROVAL_STATE_DIR` (default `data/state/rfp_approval/`). Not the in-memory saver. |
| Thread ids | Parent `rfp-{ticket_id}`. Branch `rfp-{ticket_id}:{department_id}`. A resume command is sent only to that branch thread. |
| Interrupt | `interrupt` inside `await_decision` on the branch. The parent graph does not interrupt. Opening one branch does not clear another branch's checkpoint. |
| Resume | `Command(resume=decision)` on that branch thread only. Invalid actions are rejected before `Command` is sent. |
| Human actions | `approve`, `reject`, `request_changes`. The approver recorded is the briefing owner of that department. |
| Reject / changes | That department only returns to its Part 2 generator. Other checkpoints stay put. This is not a new ticket and not a rerun of intake. |
| Iteration limit | `DEFAULT_APPROVAL_ITERATIONS` is 2 (`RFP_APPROVAL_MAX_ITERATIONS`). It counts returns to the generator. The next request stops the branch as `changes_exhausted` and does not build the document. |
| Guardrails | Action, department, note length, and capacity numbers are checked before resume. An empty draft cannot be approved. A patient-information hold cannot be approved. `part2_guard` of `phi_review_required` does not call the generator. |
| Arbitration | Node `arbitrate` reads structured facts only. Triggers and arbiters are the briefing table below. No LLM call. |
| Document | Built only when every department `approval_status` is `approved`, no trigger still blocks, and the text has no patient identifier. Status becomes `done`. |
| Statuses | `waiting_for_approval` while any sign-off is open. `done` when the document row exists. No new status names. |
| API | Same FastAPI app. `POST /rfp/tickets/{id}/approval` returns 202. `POST /rfp/tickets/{id}/approval/{department_id}` resumes that department. |
| UI | `/rfp` in the backoffice gains start, per-department decisions, the trace order, and the final document. |
| Reproducible path | `scripts/complete_rfp_approval.py` and `tests/pipelines/test_rfp_approval.py` drive simulated resumes. |

## Approvers

| `department_id` | Owner who signs |
|-----------------|-----------------|
| `revenue` | Tom Callahan |
| `clinical` | Dr. Marcus Reid |
| `compliance` | Claire Whitfield |

Compliance sign-off is mandatory. There is no extra executive rung.

## Arbitration

Facts are booleans and integers: `contains_phi`, affirmed `has_baa` / `has_dpa` / `has_uk_gdpr`, `committed_capacity`, and `covered_population`. Phrase checks only fill those fields. The arbiter does not read free text.

| Trigger id | When | Arbiter | Rule |
|------------|------|---------|------|
| `phi-detected` | Any section `contains_phi`, or `part2_guard` is `phi_review_required` | Claire Whitfield | Hard stop. The document is not generated. The intake hold does not call the generator. |
| `baa-dpa-mismatch` | US client without an affirmed BAA on compliance, UK client without an affirmed DPA that cites UK GDPR, or any section that affirms the other country's instrument | Claire Whitfield | `approve` is refused on those sections until `request_changes` produces the country-correct clause. |
| `capacity-vs-population` | `committed_capacity` is an integer and is lower than the covered population | Tom Callahan | Applied only when patient information is not blocking. `approve` is refused on revenue and clinical until the population is reduced or capacity is raised, then those sections are revised. |

Priority when more than one trigger is true: patient information, then the privacy clause, then capacity. Claire's hold wins over Tom's rule. Tom's rule is stored with `applied: false` until the patient-information hold is clear.

## Design answers

1. A reject or a request for changes sends that department back to its Part 2 generator with the note. The other departments stay on their checkpoints. After two generator returns, that branch stops and the document is not built. The ticket is not discarded and intake is not run again.
2. The interrupt packet shows the owner, client, country, currency, program, covered population, that department's draft, whether evaluation passed, the failed rule ids, the feedback line, the hold that binds this department, and how many changes have been used. It does not include the other drafts.
3. Conflict detection reads the structured facts above. The three trigger ids are the only ones the arbiter can fire. Part 1 field disagreements stay on the ticket as notes. They are not resolved by a model.

## What the human sees, and what is automatic

Automatic guardrails reject a bad payload, an empty draft, a patient-information approval, and a wrong privacy clause. The interrupt is only the human choice to approve, reject, or request changes.

## Final document

Stored as `rfp_final_document` and returned on the ticket. Fields match the briefing entity: `ticket_id`, `sections`, `currency`, `generated_at`, plus the markdown Sales can read. Currency follows `client_country` (USD or GBP). The markdown names each owner and the time they signed.

## Tests the rubric needs

- Interrupt, then resume, on one department, without running `load_handoff` again.
- Approve clinical while revenue's checkpoint is still on `await_decision`.
- Two tickets do not share thread ids or checkpoints.
- The generator is called at most twice for one department, then the branch stops.
- Each briefing trigger fires from structured facts and names Claire Whitfield or Tom Callahan.
- A fixture runs Part 1 state through Part 2 and simulated Part 3 approvals to a `done` document.
- Trace events include agent, input, output, and timestamp.

## Out of scope

Closing MS9, saving the Results file before human approval, and a live click-through when the API is not running.

## Agent instructions

1. Implement this stamp under `data/pipelines/rfp_approval/` and the existing FastAPI app and `/rfp` page.
2. Do not extend `services/knowledge_agent`, the Part 1 graph, or the Part 2 graph.
3. Keep thread ids namespaced by ticket and department. Resume one department at a time.
4. Keep the iteration limit in code at 2 unless `RFP_APPROVAL_MAX_ITERATIONS` overrides it.
5. Resolve only `phi-detected`, `baa-dpa-mismatch`, and `capacity-vs-population`, using Claire Whitfield and Tom Callahan as specified above.
6. Do not generate the final document before every department is approved.
7. Do not store or display an unredacted patient name or diagnosis.
8. Do not save `memory-bank/evaluations/Results/` for this part until the human approves the results in chat.
9. Do not commit checkpoint files, `data/raw/rfp/` artifacts, or `.env` files.
10. Do not rewrite this plan file. Add a later stamp for the implementation.
11. Do not close MS9 from this stamp.
