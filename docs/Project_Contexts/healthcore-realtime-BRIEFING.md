# BRIEFING — HealthCore: Real-Time Systems (Part 2)

Local contract for the compliance-assistant WebSocket. Part 1 SSE field names stay on the RFP stream only.

No patient identifier may appear in an event, payload, log, or chat message.

## Agent

The existing compliance assistant. Do not change its tools or its graph. The people on this channel are internal staff.

`agent_id` is `compliance_assistant`.

## Chat session

`session_id`, `agent_id`, `user_id` (staff, never a patient), `status` (`active`, `interrupted`, `closed`), `created_at`.

`thread_id` is the same value as `session_id`.

## Events

`token_chunk`: `session_id`, `token`, `sequence`

`interrupt_requested`: `session_id`, `new_input`

`generation_interrupted`: `session_id`, `message_id`, `status` `interrupted`

`generation_completed`: `session_id`, `message_id`

`session_snapshot`: `session_id`, `messages`

`user_message`: `session_id`, `text`

`chat_rejected`: `session_id`, `reason` (`empty`, `too_long`, `not_allowed`). The text is not copied into the event.

## Channel

One channel per session: `chat.<session_id>`. The agent publishes once. Each socket has its own queue. Redis is not required.
