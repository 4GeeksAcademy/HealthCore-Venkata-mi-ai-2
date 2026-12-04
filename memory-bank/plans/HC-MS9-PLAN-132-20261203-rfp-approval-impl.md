---
stamp: HC-MS9-PLAN-132
sequence: 132
milestone: MS9
date: 2026-12-03
title: Agentic RFP Approval and Completion Implementation
status: implemented
phase: implementation
summary: >
  Part 3 sign-off is in place. Each department pauses on its own checkpoint
  thread, a resume continues only that thread, and the final proposal is
  stored when Tom Callahan, Dr. Marcus Reid, and Claire Whitfield have all
  approved. Claire Whitfield and Tom Callahan arbitrate the briefing triggers.
  The evaluation file stays unsaved until the human approves the chat result.
related_paths:
  - memory-bank/plans/HC-MS9-PLAN-131-20261203-rfp-approval-plan.md
  - docs/Project_Contexts/healthcore-rfp-BRIEFING.md
  - data/pipelines/rfp_approval/
  - data/pipelines/rfp_intake/models.py
  - data/pipelines/rfp_intake/service.py
  - data/pipelines/rfp_intake/store.py
  - services/api/app/routers/rfp.py
  - services/api/tests/test_rfp.py
  - scripts/complete_rfp_approval.py
  - tests/pipelines/test_rfp_approval.py
  - uis/backoffice/app/(internal)/rfp/page.tsx
do_not_repeat:
  - Add approval nodes to the knowledge-agent graph, the Part 1 intake graph, or the Part 2 response graph
  - Let an LLM vote on phi-detected, baa-dpa-mismatch, or capacity-vs-population
  - Share one checkpoint thread across tickets or departments
  - Generate the final document before every active department is approved
  - Store or show an unredacted patient name or diagnosis
  - Save the Part 3 evaluation Results file before the human approves the chat result
  - Rewrite PLAN-125 through PLAN-131
  - Commit data/state/rfp_approval checkpoints, data/raw/rfp uploads, or .env files
  - Close MS9 from this stamp
---

# HC-MS9-PLAN-132 — Agentic RFP Approval and Completion Implementation

Implements [HC-MS9-PLAN-131](./HC-MS9-PLAN-131-20261203-rfp-approval-plan.md).

## What shipped

- Graph `healthcore_rfp_approval` and branch graph `healthcore_rfp_approval_branch` under `data/pipelines/rfp_approval/`.
- Checkpoints in SQLite. Parent thread `rfp-{ticket_id}`. Branch thread `rfp-{ticket_id}:{department_id}`.
- `interrupt` on `await_decision`. Resume is `Command` on that branch only.
- Iteration limit defaults to 2 (`RFP_APPROVAL_MAX_ITERATIONS`).
- Arbiter resolves `phi-detected` and `baa-dpa-mismatch` as Claire Whitfield, and `capacity-vs-population` as Tom Callahan. No model call.
- Final row `rfp_final_document`. Ticket status `waiting_for_approval`, then `done`.
- `POST /rfp/tickets/{id}/approval` and `POST /rfp/tickets/{id}/approval/{department_id}`.
- Backoffice `/rfp` can start approval, record a decision, and show the trace and the document.
- Reproducible path: `uv run python scripts/complete_rfp_approval.py`.

## Checks in this session

- Pipeline pytest for Part 3: **13 passed**.
- Part 1 and Part 2 RFP pipeline pytest: **13 passed**.
- API pytest for RFP routes: **9 passed**.
- Fixture script printed a `done` proposal for Meridian Manufacturing in USD, signed by Tom Callahan, Dr. Marcus Reid, and Claire Whitfield.
- Backoffice `node_modules` is not installed here, so eslint and `tsc` were not run. The page was not clicked through.

## Agent instructions

1. Do not bolt this work onto `services/knowledge_agent`, the Part 1 graph, or the Part 2 graph.
2. Do not save `memory-bank/evaluations/Results/` for this part until the human approves the results in chat.
3. Keep the three briefing triggers and the two named arbiters. Do not add an executive rung.
4. A `part2_guard` of `phi_review_required` must not call the generator and must not set `done`.
5. The human commits. Do not commit on their behalf.
6. Do not commit checkpoint files or `.env` files.
7. Do not close MS9 from this stamp.
8. Do not rewrite PLAN-131.
