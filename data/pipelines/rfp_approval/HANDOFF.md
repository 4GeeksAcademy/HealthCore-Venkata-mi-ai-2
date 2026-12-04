# RFP approval handoff (Part 3)

Part 3 starts when `evaluation_closed` is true and the ticket status is `under_evaluation` or `needs_human_review`. It does not convert the PDF and it does not rerun Part 1.

Thread ids:

- Parent: `rfp-{ticket_id}`
- Department branch: `rfp-{ticket_id}:{department_id}`

A resume is a `Command` on that branch thread only.

While any department is still interrupted, status is `waiting_for_approval`. When the final document row exists, status is `done`.

Arbitration trigger ids are `phi-detected`, `baa-dpa-mismatch`, and `capacity-vs-population`. Claire Whitfield decides the first two. Tom Callahan decides capacity, and only after patient information is clear.

`RFP_APPROVAL_MAX_ITERATIONS` defaults to 2. That is the number of times one department may return to its generator.
