# BRIEFING — HealthCore: Real-Time Systems (Part 1)

Local contract for the SSE notification part. The RFP company briefing is unchanged.

No patient identifier may appear in an event, payload, log, or notification.

## RFP ticket event

Reuse the existing ticket fields. Emit `rfp_ticket_created` when a ticket is stored with `status` `analyzing`.

`data` fields: `ticket_id`, `rfp_id`, `client_name`, `client_country`, `program_type`, `status`, `created_at`.

`rfp_id` and the client fields may be empty at registration. Do not send the PDF or the file name.

## Optional metric alert

Emit `kpi_threshold_alert` when a location crosses either executive threshold:

- no-show rate above 25 percent
- billing denial rate above 10 percent

`data` fields: `location_id`, `kpi`, `value`, `threshold`. No patient fields.
