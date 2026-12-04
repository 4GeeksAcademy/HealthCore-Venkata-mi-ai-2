"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ErrorActions } from "@/components/async/ErrorActions";
import { useNotificationStream } from "@/components/notifications/useNotificationStream";
import { ApiError, authedFetch } from "@/lib/authed-fetch";
import { insertTicket } from "@/lib/sse-notifications";

type Evaluation = {
  overall_pass?: boolean;
  feedback_for_generator?: string;
  review_state?: string;
  provisional?: boolean;
  readability?: { pass?: boolean };
  relevance?: { pass?: boolean; missing_aspects?: string[] };
  compliance?: { pass?: boolean; violations?: { rule_id?: string; detail?: string }[] };
};

type Section = {
  department_id?: string;
  owner_name?: string;
  owner_role?: string;
  key_aspects?: string[];
  open_questions?: string[];
  draft_content?: string;
  draft_withheld?: boolean;
  review_state?: string;
  provisional?: boolean;
  contains_phi?: boolean;
  evaluation?: Evaluation | null;
  approval_status?: string;
  approver?: string;
  approved_at?: string;
  approval_hold?: string;
};

type TicketSummary = {
  ticket_id: string;
  rfp_id?: string | null;
  status: string;
  original_filename?: string;
  phi_detected?: boolean;
  client_name?: string;
  discard_message?: string;
  pipeline_message?: string;
  part2_outcome?: string;
  created_at?: string;
};

type TicketDetail = TicketSummary & {
  metadata?: {
    client_name?: string;
    client_country?: string;
    program_type?: string;
    covered_population?: number | null;
    deadline?: string;
    budget_range?: string;
    currency?: string;
    cost_band?: string;
    estimated_tokens?: number;
    flesch_reading_ease?: number | null;
    flesch_kincaid_grade?: number | null;
    gunning_fog?: number | null;
    readability_note?: string;
    open_questions?: string[];
  } | null;
  sections?: Section[];
  sales_summary?: string;
  part2_guard?: string;
  part2_outcome?: string;
  conflicts?: { field?: string; resolution?: string }[];
  evaluation_closed?: boolean;
  status_trail?: string[];
  approval_trace?: { agent?: string; node?: string; timestamp?: string }[];
  final_document?: { currency?: string; body_markdown?: string; generated_at?: string } | null;
};

const STATUS_LABEL: Record<string, string> = {
  analyzing: "Analyzing",
  intake_complete: "Intake complete",
  drafting: "Drafting",
  under_evaluation: "Under evaluation",
  needs_human_review: "Needs human review",
  waiting_for_approval: "Waiting for approval",
  done: "Done",
  discarded: "Discarded",
  failed: "Failed",
};

function statusLabel(ticket: { status: string; part2_outcome?: string }): string {
  if (ticket.status === "waiting_for_approval" || ticket.status === "done") {
    return STATUS_LABEL[ticket.status] ?? ticket.status;
  }
  if (ticket.part2_outcome === "passed" && ticket.status === "under_evaluation") {
    return "Evaluation passed";
  }
  return STATUS_LABEL[ticket.status] ?? ticket.status;
}

function isLive(ticket: { status: string; part2_outcome?: string }): boolean {
  if (ticket.status === "waiting_for_approval" || ticket.status === "analyzing" || ticket.status === "drafting") {
    return true;
  }
  if (ticket.status === "under_evaluation") {
    return ticket.part2_outcome !== "passed" && ticket.part2_outcome !== "needs_human_review";
  }
  return false;
}

function statusClass(status: string, outcome?: string): string {
  if (status === "waiting_for_approval" || status === "done" || status === "needs_human_review") {
    return `rfp-status rfp-status-${status}`;
  }
  if (outcome === "passed") {
    return "rfp-status rfp-status-passed";
  }
  return `rfp-status rfp-status-${status}`;
}

export default function RfpIntakePage() {
  const [tickets, setTickets] = useState<TicketSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<TicketDetail | null>(null);
  const [pageLoading, setPageLoading] = useState(true);
  const [pageError, setPageError] = useState<string | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [draftError, setDraftError] = useState<string | null>(null);
  const [draftRequest, setDraftRequest] = useState(false);
  const [approvalError, setApprovalError] = useState<string | null>(null);
  const [approvalBusy, setApprovalBusy] = useState<string | null>(null);
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [capacity, setCapacity] = useState<Record<string, string>>({});
  const [population, setPopulation] = useState<Record<string, string>>({});

  const loadTickets = useCallback(async () => {
    const response = await authedFetch("/rfp/tickets");
    const body = (await response.json()) as { tickets?: TicketSummary[] };
    setTickets(Array.isArray(body?.tickets) ? body.tickets : []);
  }, []);

  const loadDetail = useCallback(async (ticketId: string, quiet = false) => {
    if (!quiet) {
      setDetailLoading(true);
      setDetailError(null);
    }
    try {
      const response = await authedFetch(`/rfp/tickets/${ticketId}`);
      const body = (await response.json()) as TicketDetail;
      setDetail(body);
    } catch {
      if (!quiet) {
        setDetail(null);
        setDetailError("We couldn't load that ticket. Retry, or go back to the list.");
      }
    } finally {
      if (!quiet) {
        setDetailLoading(false);
      }
    }
  }, []);

  const refresh = useCallback(async () => {
    setPageLoading(true);
    setPageError(null);
    try {
      await loadTickets();
    } catch (caught) {
      setPageError(
        caught instanceof ApiError && caught.status === 503
          ? "RFP intake storage is not available. Please try again later."
          : "We couldn't load RFP tickets. Please try again.",
      );
    } finally {
      setPageLoading(false);
    }
  }, [loadTickets]);

  const onLiveTicket = useCallback((ticket: TicketSummary) => {
    setTickets((current) => insertTicket(current, ticket));
  }, []);

  const live = useNotificationStream({
    onTicket: onLiveTicket,
    recoverTickets: loadTickets,
  });

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await loadTickets();
        if (!cancelled) {
          setPageError(null);
        }
      } catch (caught) {
        if (!cancelled) {
          setPageError(
            caught instanceof ApiError && caught.status === 503
              ? "RFP intake storage is not available. Please try again later."
              : "We couldn't load RFP tickets. Please try again.",
          );
        }
      } finally {
        if (!cancelled) {
          setPageLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadTickets]);

  useEffect(() => {
    if (!tickets.some((ticket) => isLive(ticket)) && !(detail && isLive(detail))) {
      return;
    }
    const timer = window.setInterval(() => {
      void loadTickets().catch(() => {
        setUploadError("We couldn't refresh ticket status. The page will try again.");
      });
      if (selectedId) {
        void loadDetail(selectedId, true);
      }
    }, 3000);
    return () => window.clearInterval(timer);
  }, [tickets, selectedId, detail, loadTickets, loadDetail]);

  async function onUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const input = form.elements.namedItem("rfp");
    const file = input instanceof HTMLInputElement ? input.files?.[0] : undefined;
    if (!file || uploading) return;
    setUploading(true);
    setUploadError(null);
    try {
      const body = new FormData();
      body.append("file", file);
      const response = await authedFetch("/rfp/tickets", { method: "POST", body });
      const accepted = (await response.json()) as { ticket_id?: string };
      form.reset();
      await loadTickets();
      if (accepted?.ticket_id) {
        setSelectedId(accepted.ticket_id);
        await loadDetail(accepted.ticket_id);
      }
    } catch (caught) {
      setUploadError(
        caught instanceof ApiError && caught.message
          ? caught.message
          : "That PDF could not be uploaded. Please try again.",
      );
    } finally {
      setUploading(false);
    }
  }

  async function onDraft(ticketId: string) {
    setDraftRequest(true);
    setDraftError(null);
    try {
      await authedFetch(`/rfp/tickets/${ticketId}/draft`, { method: "POST" });
      await loadTickets();
      await loadDetail(ticketId);
    } catch (caught) {
      setDraftError(
        caught instanceof ApiError && caught.status === 409
          ? "This ticket is not ready for a proposal draft."
          : "We couldn't start the proposal draft. Please try again.",
      );
    } finally {
      setDraftRequest(false);
    }
  }

  async function onReprocess(ticketId: string) {
    setDetailError(null);
    try {
      await authedFetch(`/rfp/tickets/${ticketId}/reprocess`, { method: "POST" });
      await loadTickets();
      await loadDetail(ticketId);
    } catch {
      setDetailError("This ticket could not be queued again. Retry, or contact HealthCore Digital support.");
    }
  }

  function wholeNumber(raw: string): number | null {
    const trimmed = raw.trim();
    if (!trimmed) return null;
    if (!/^\d+$/.test(trimmed)) return Number.NaN;
    return Number(trimmed);
  }

  async function onStartApproval(ticketId: string) {
    setApprovalBusy("start");
    setApprovalError(null);
    try {
      await authedFetch(`/rfp/tickets/${ticketId}/approval`, { method: "POST" });
      await loadTickets();
      await loadDetail(ticketId);
    } catch (caught) {
      setApprovalError(
        caught instanceof ApiError && caught.status === 409
          ? "This ticket is not ready for department approval."
          : "We couldn't start department approval. Please try again.",
      );
    } finally {
      setApprovalBusy(null);
    }
  }

  async function onDecision(ticketId: string, departmentId: string, action: string) {
    const capacityValue = wholeNumber(capacity[departmentId] ?? "");
    const populationValue = wholeNumber(population[departmentId] ?? "");
    if (Number.isNaN(capacityValue) || Number.isNaN(populationValue)) {
      setApprovalError("Capacity and population must be a whole number.");
      return;
    }
    setApprovalBusy(departmentId);
    setApprovalError(null);
    const payload: {
      action: string;
      note: string;
      committed_capacity?: number;
      covered_population?: number;
    } = {
      action,
      note: notes[departmentId] ?? "",
    };
    if (typeof capacityValue === "number") payload.committed_capacity = capacityValue;
    if (typeof populationValue === "number") payload.covered_population = populationValue;
    try {
      await authedFetch(`/rfp/tickets/${ticketId}/approval/${departmentId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      await loadTickets();
      await loadDetail(ticketId);
    } catch (caught) {
      setApprovalError(
        caught instanceof ApiError && caught.status === 409
          ? "That department is not waiting for a decision."
          : caught instanceof ApiError && caught.status === 400
            ? "Choose approve, reject, or request changes."
            : "We couldn't record that decision. Please try again.",
      );
    } finally {
      setApprovalBusy(null);
    }
  }

  const metadata = detail?.metadata;

  return (
    <main className="app-shell">
      <div className="page-frame">
        <section className="page-header">
          <p className="eyebrow">HealthCore Digital · Revenue Cycle</p>
          <h1>RFP intake</h1>
          <p>
            Upload an institutional PDF. A new ticket appears on this screen as
            soon as it is registered. After intake, Revenue Cycle can draft a
            pricing section, and each department owner can sign off before the
            final proposal is assembled.
          </p>
          <p>Do not upload documents that name a patient or include a diagnosis.</p>
          <div className="inline-actions">
            <Link className="link-button secondary" href="/" prefetch={false}>
              Back to welcome
            </Link>
          </div>
        </section>

        {pageLoading ? (
          <section className="section-card" aria-busy="true">
            <p className="muted-text" role="status">
              Loading tickets…
            </p>
          </section>
        ) : null}

        {pageError ? (
          <section className="section-card" role="alert">
            <h2>Tickets are unavailable</h2>
            <p>{pageError}</p>
            <ErrorActions onRetry={() => void refresh()} />
          </section>
        ) : null}

        {!pageLoading && !pageError ? (
          <>
            <section className="section-card">
              <h2>Upload a PDF</h2>
              <form className="field" onSubmit={onUpload}>
                <label htmlFor="rfp">Request for proposal (PDF only)</label>
                <input id="rfp" name="rfp" type="file" accept="application/pdf,.pdf" required />
                <div className="inline-actions">
                  <button className="button" type="submit" disabled={uploading}>
                    {uploading ? "Uploading…" : "Create ticket"}
                  </button>
                </div>
              </form>
              {uploadError ? (
                <div role="alert">
                  <p className="field-error">{uploadError}</p>
                  <ErrorActions onRetry={() => setUploadError(null)} retryLabel="Dismiss" />
                </div>
              ) : null}
            </section>

            <section className="section-card" aria-live="polite">
              <h2>Live notices</h2>
              {live.status === "connecting" ? <p className="muted-text">Connecting to live notices…</p> : null}
              {live.status === "live" ? <p className="muted-text">New proposal tickets appear here without a refresh.</p> : null}
              {live.status === "reconnecting" ? <p className="muted-text">Reconnecting… missed tickets are loaded again when the connection returns.</p> : null}
              {live.status === "error" ? (
                <div role="alert">
                  <p>{live.error ?? "Live notices are unavailable."}</p>
                  <ErrorActions onRetry={live.retry} />
                </div>
              ) : null}
              {live.notices.map((notice) => (
                <p className="rfp-live-notice" key={notice.ticket_id}>
                  New proposal ticket {notice.ticket_id} needs processing. Status: {notice.status || "analyzing"}.
                  {notice.client_name ? ` Client: ${notice.client_name}.` : ""}
                </p>
              ))}
              {live.alerts.map((alert) => (
                <p className="rfp-kpi-alert" key={alert.id}>
                  {alert.location_id}: {alert.kpi === "denial_rate" ? "billing denial rate" : "no-show rate"} is {alert.value}% (limit {alert.threshold}%).
                </p>
              ))}
            </section>

            <section className="section-card">
              <h2>Tickets</h2>
              {tickets.length === 0 ? (
                <p className="muted-text">No RFPs have been uploaded yet.</p>
              ) : (
                <div className="rfp-list">
                  {tickets.map((ticket) => (
                    <button
                      key={ticket.ticket_id}
                      type="button"
                      className="button secondary"
                      onClick={() => {
                        setSelectedId(ticket.ticket_id);
                        void loadDetail(ticket.ticket_id);
                      }}
                    >
                      <span className={statusClass(ticket.status, ticket.part2_outcome)}>
                        {statusLabel(ticket)}
                      </span>{" "}
                      {ticket.client_name || ticket.original_filename || ticket.ticket_id}
                    </button>
                  ))}
                </div>
              )}
            </section>

            {selectedId ? (
              <section className="section-card" aria-busy={detailLoading}>
                {detailLoading ? (
                  <p className="muted-text" role="status">
                    Loading ticket…
                  </p>
                ) : null}
                {detailError ? (
                  <div role="alert">
                    <p>{detailError}</p>
                    <ErrorActions onRetry={() => void loadDetail(selectedId)} />
                  </div>
                ) : null}
                {detail && !detailError ? (
                  <>
                    <header>
                      <h2>{detail.client_name || detail.original_filename || "Ticket"}</h2>
                      <p>
                        <span className={statusClass(detail.status, detail.part2_outcome)}>
                          {statusLabel(detail)}
                        </span>
                        {detail.rfp_id ? ` · ${detail.rfp_id}` : ""}
                      </p>
                    </header>
                    {detail.phi_detected ? (
                      <p className="rfp-banner">
                        Patient information was detected and removed. Claire Whitfield
                        (Compliance) must review before any proposal draft.
                      </p>
                    ) : null}
                    {detail.status === "discarded" ? (
                      <p>{detail.discard_message || "This document was discarded."}</p>
                    ) : null}
                    {detail.status === "failed" ? (
                      <p>{detail.pipeline_message || "Analysis did not finish."}</p>
                    ) : null}
                    {detail.status === "analyzing" || detail.status === "drafting" || detail.status === "under_evaluation" ? (
                      <p className="muted-text" role="status">
                        {detail.part2_outcome === "passed"
                          ? "Evaluation passed. Each department owner can sign the section next."
                          : "This ticket is still running. This page refreshes every few seconds."}
                      </p>
                    ) : null}
                    {detail.status === "waiting_for_approval" ? (
                      <p className="rfp-banner" role="status">
                        Waiting for approval. One department can sign while another is still waiting.
                      </p>
                    ) : null}
                    {detail.status === "done" ? (
                      <p className="rfp-banner" role="status">
                        The final proposal is ready for Tom Callahan.
                      </p>
                    ) : null}
                    {detail.status === "needs_human_review" ? (
                      <p className="rfp-banner">
                        Provisional draft. Automatic review did not pass. Tom Callahan
                        should not send it until a person reviews the section.
                        {detail.pipeline_message ? ` ${detail.pipeline_message}` : ""}
                      </p>
                    ) : null}
                    {draftError ? (
                      <div role="alert">
                        <p>{draftError}</p>
                        <ErrorActions onRetry={() => void onDraft(detail.ticket_id)} />
                      </div>
                    ) : null}
                    {detail.sales_summary ? <p>{detail.sales_summary}</p> : null}
                    {metadata ? (
                      <p>
                        {metadata.client_country ? `Country ${metadata.client_country}. ` : ""}
                        {metadata.program_type ? `Program ${metadata.program_type}. ` : ""}
                        {metadata.covered_population != null
                          ? `Covered population ${metadata.covered_population}. `
                          : ""}
                        {metadata.currency ? `Currency ${metadata.currency}. ` : ""}
                        {metadata.deadline ? `Deadline ${metadata.deadline}. ` : ""}
                        {metadata.cost_band ? `Processing cost ${metadata.cost_band}.` : ""}
                      </p>
                    ) : null}
                    {metadata?.readability_note ? <p>{metadata.readability_note}</p> : null}
                    {(detail.sections ?? []).map((section) => (
                      <article key={section.department_id}>
                        <h3>
                          Ask {section.owner_name || "the department owner"} (
                          {section.department_id})
                        </h3>
                        <p className="muted-text">{section.owner_role}</p>
                        <ul>
                          {(section.key_aspects ?? []).length === 0 ? (
                            <li>No department-specific passage was found.</li>
                          ) : (
                            (section.key_aspects ?? []).map((aspect) => <li key={aspect}>{aspect}</li>)
                          )}
                        </ul>
                        {(section.open_questions ?? []).length > 0 ? (
                          <p>Open: {(section.open_questions ?? []).join(" ")}</p>
                        ) : null}
                        {section.provisional ? (
                          <p className="rfp-banner">
                            Provisional draft for {section.owner_name || "the department owner"}.
                            This section is not ready to send.
                          </p>
                        ) : null}
                        {section.draft_withheld ? (
                          <p>The draft was withheld because it contained patient information.</p>
                        ) : null}
                        {section.draft_content ? <p className="rfp-draft">{section.draft_content}</p> : null}
                        {section.evaluation ? (
                          <p className="muted-text">
                            Readability {section.evaluation.readability?.pass ? "passed" : "needs another pass"}.
                            {" "}
                            Relevance {section.evaluation.relevance?.pass ? "passed" : "needs another pass"}.
                            {" "}
                            Compliance {section.evaluation.compliance?.pass ? "passed" : "needs another pass"}.
                            {section.evaluation.feedback_for_generator
                              ? ` ${section.evaluation.feedback_for_generator}`
                              : ""}
                          </p>
                        ) : null}
                        {section.approval_status === "approved" ? (
                          <p>
                            Approved by {section.approver || section.owner_name || "the department owner"}
                            {section.approved_at ? ` at ${section.approved_at}` : ""}.
                          </p>
                        ) : null}
                        {section.approval_hold ? <p className="rfp-banner">{section.approval_hold}</p> : null}
                        {detail.status === "waiting_for_approval" && section.approval_status !== "approved" && section.approval_status !== "changes_exhausted" ? (
                          <div className="field">
                            <label htmlFor={`note-${section.department_id}`}>
                              Note for {section.owner_name || "the department owner"}
                            </label>
                            <textarea
                              id={`note-${section.department_id}`}
                              value={notes[section.department_id ?? ""] ?? ""}
                              onChange={(event) =>
                                setNotes((current) => ({
                                  ...current,
                                  [section.department_id ?? ""]: event.target.value,
                                }))
                              }
                            />
                            {section.department_id === "revenue" || section.department_id === "clinical" ? (
                              <>
                                <label htmlFor={`capacity-${section.department_id}`}>Committed capacity</label>
                                <input
                                  id={`capacity-${section.department_id}`}
                                  inputMode="numeric"
                                  value={capacity[section.department_id] ?? ""}
                                  onChange={(event) =>
                                    setCapacity((current) => ({
                                      ...current,
                                      [section.department_id ?? ""]: event.target.value,
                                    }))
                                  }
                                />
                                <label htmlFor={`population-${section.department_id}`}>Covered population</label>
                                <input
                                  id={`population-${section.department_id}`}
                                  inputMode="numeric"
                                  value={population[section.department_id] ?? ""}
                                  onChange={(event) =>
                                    setPopulation((current) => ({
                                      ...current,
                                      [section.department_id ?? ""]: event.target.value,
                                    }))
                                  }
                                />
                              </>
                            ) : null}
                            <div className="inline-actions">
                              <button
                                type="button"
                                className="button"
                                disabled={approvalBusy === section.department_id}
                                onClick={() => void onDecision(detail.ticket_id, section.department_id ?? "", "approve")}
                              >
                                Approve
                              </button>
                              <button
                                type="button"
                                className="button secondary"
                                disabled={approvalBusy === section.department_id}
                                onClick={() => void onDecision(detail.ticket_id, section.department_id ?? "", "request_changes")}
                              >
                                Request changes
                              </button>
                              <button
                                type="button"
                                className="button secondary"
                                disabled={approvalBusy === section.department_id}
                                onClick={() => void onDecision(detail.ticket_id, section.department_id ?? "", "reject")}
                              >
                                Reject
                              </button>
                            </div>
                          </div>
                        ) : null}
                        {section.approval_status === "changes_exhausted" ? (
                          <p>The change limit for this department was reached. The proposal was not sent.</p>
                        ) : null}
                      </article>
                    ))}
                    {(metadata?.open_questions ?? []).length > 0 ? (
                      <p>Ticket questions: {(metadata?.open_questions ?? []).join(" ")}</p>
                    ) : null}
                    {(detail.conflicts ?? []).length > 0 ? (
                      <p>
                        Departments disagreed on{" "}
                        {(detail.conflicts ?? []).map((conflict) => conflict.field).filter(Boolean).join(", ")}.
                        Intake left that note for this approval step.
                      </p>
                    ) : null}
                    {detail.final_document?.body_markdown ? (
                      <article>
                        <h3>Final proposal</h3>
                        <p className="rfp-draft">{detail.final_document.body_markdown}</p>
                      </article>
                    ) : null}
                    {(detail.approval_trace ?? []).length > 0 ? (
                      <article>
                        <h3>What ran</h3>
                        <ol>
                          {(detail.approval_trace ?? []).map((event, index) => (
                            <li key={`${event.timestamp ?? "step"}-${event.node ?? "node"}-${index}`}>
                              {event.agent || "agent"} · {event.node || "step"}
                              {event.timestamp ? ` · ${event.timestamp}` : ""}
                            </li>
                          ))}
                        </ol>
                      </article>
                    ) : null}
                    {approvalError ? (
                      <div role="alert">
                        <p>{approvalError}</p>
                        <ErrorActions
                          onRetry={() =>
                            detail.status === "waiting_for_approval"
                              ? void loadDetail(detail.ticket_id)
                              : void onStartApproval(detail.ticket_id)
                          }
                        />
                      </div>
                    ) : null}
                    {detail.status === "intake_complete" ? (
                      <div className="inline-actions">
                        <button
                          type="button"
                          className="button"
                          disabled={draftRequest}
                          onClick={() => void onDraft(detail.ticket_id)}
                        >
                          {draftRequest ? "Starting draft…" : "Draft the proposal"}
                        </button>
                      </div>
                    ) : null}
                    {detail.evaluation_closed &&
                    (detail.status === "under_evaluation" || detail.status === "needs_human_review") ? (
                      <div className="inline-actions">
                        <button
                          type="button"
                          className="button"
                          disabled={approvalBusy === "start"}
                          onClick={() => void onStartApproval(detail.ticket_id)}
                        >
                          {approvalBusy === "start" ? "Starting approval…" : "Start department approval"}
                        </button>
                      </div>
                    ) : null}
                    {detail.status === "failed" || detail.status === "discarded" ? (
                      <div className="inline-actions">
                        <button
                          type="button"
                          className="button"
                          onClick={() => void onReprocess(detail.ticket_id)}
                        >
                          Run again
                        </button>
                      </div>
                    ) : null}
                  </>
                ) : null}
              </section>
            ) : null}
          </>
        ) : null}
      </div>
    </main>
  );
}
