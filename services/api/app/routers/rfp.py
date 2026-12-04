"""RFP intake routes on the existing HealthCore API. The graph lives in data/pipelines."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.deps.auth import get_current_user
from app.notifications.events import KpiRejected, publish_rfp_ticket_created, scan_kpi_thresholds
from app.notifications.hub import iter_sse, parse_last_event_id

logger = logging.getLogger(__name__)


def _ensure_repo_on_path() -> None:
    for parent in Path(__file__).resolve().parents:
        if (parent / "data" / "pipelines" / "rfp_intake").is_dir():
            if str(parent) not in sys.path:
                sys.path.insert(0, str(parent))
            return


_ensure_repo_on_path()
from data.pipelines.rfp_intake import service as rfp_service  # noqa: E402

router = APIRouter(prefix="/rfp", tags=["rfp"])

_UPLOAD_MESSAGES = {
    "not_pdf": "Upload a PDF request for proposal.",
    "too_large": "That PDF is too large. The limit is 15 MB.",
    "empty": "That PDF is empty.",
}

_KPI_MESSAGES = {
    "location_id": "Use a location id such as us-tx-001.",
    "rate": "Send a rate from 0 to 100.",
    "rates": "Send location rates as numbers.",
}

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


class TicketAccepted(BaseModel):
    ticket_id: str
    status: str


class SectionOut(BaseModel):
    department_id: str
    owner_name: str = ""
    owner_role: str = ""
    key_aspects: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    contains_phi: bool = False
    draft_content: str = ""
    draft_withheld: bool = False
    review_state: str = ""
    provisional: bool = False
    evaluation: dict | None = None
    approval_status: str = ""
    approver: str = ""
    approved_at: str = ""
    approval_hold: str = ""


class MetadataOut(BaseModel):
    client_name: str = ""
    client_country: str = ""
    program_type: str = ""
    covered_population: int | None = None
    deadline: str = ""
    budget_range: str = ""
    currency: str = ""
    departments_needed: list[str] = Field(default_factory=list)
    flesch_reading_ease: float | None = None
    flesch_kincaid_grade: float | None = None
    gunning_fog: float | None = None
    word_count: int = 0
    estimated_tokens: int = 0
    cost_band: str = ""
    open_questions: list[str] = Field(default_factory=list)
    readability_note: str = ""


class TicketSummary(BaseModel):
    ticket_id: str
    rfp_id: str | None = None
    status: str
    original_filename: str = ""
    phi_detected: bool = False
    handoff_ready: bool = False
    discard_reason_code: str | None = None
    discard_message: str = ""
    pipeline_error_code: str | None = None
    pipeline_message: str = ""
    client_name: str = ""
    client_country: str = ""
    part2_outcome: str = ""
    created_at: str
    updated_at: str


class TicketDetail(TicketSummary):
    pdf_stored: bool = False
    metadata: MetadataOut | None = None
    sections: list[SectionOut] = Field(default_factory=list)
    sales_summary: str = ""
    conflicts: list[dict] = Field(default_factory=list)
    part2_guard: str = ""
    part2_outcome: str = ""
    evaluation_closed: bool = False
    status_trail: list[str] = Field(default_factory=list)
    arbitration: list[dict] = Field(default_factory=list)
    approval_trace: list[dict] = Field(default_factory=list)
    final_document: FinalDocumentOut | None = None


class TicketList(BaseModel):
    tickets: list[TicketSummary]


class FinalDocumentOut(BaseModel):
    ticket_id: str = ""
    currency: str = ""
    sections: list[dict] = Field(default_factory=list)
    body_markdown: str = ""
    generated_at: str = ""


class ApprovalDecision(BaseModel):
    action: str
    note: str = ""
    committed_capacity: int | None = None
    covered_population: int | None = None


class KpiScan(BaseModel):
    denial_rate_by_location: dict[str, float] = Field(default_factory=dict)
    no_show_rate_by_location: dict[str, float] = Field(default_factory=dict)


def _notify_registered(ticket_id: str) -> None:
    try:
        view = rfp_service.get_ticket(ticket_id)
    except (rfp_service.RfpDatabaseUnconfigured, rfp_service.RfpStorageError):
        logger.error("rfp notification skipped ticket_id=%s", ticket_id)
        return
    if not view:
        return
    try:
        publish_rfp_ticket_created(view)
    except Exception:
        logger.error("rfp notification skipped ticket_id=%s", ticket_id)


def init_rfp_storage() -> None:
    try:
        rfp_service.init_schema()
    except Exception:
        logger.warning("rfp schema init skipped")


def _storage_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="RFP intake storage is not available. Please try again later.",
    )


@router.post("/tickets", response_model=TicketAccepted, status_code=status.HTTP_202_ACCEPTED)
async def create_ticket(
    file: UploadFile = File(...),
    _user: dict = Depends(get_current_user),
) -> TicketAccepted:
    content = await file.read()
    try:
        ticket_id = rfp_service.accept_upload(file.filename or "upload.pdf", content)
    except rfp_service.UploadRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_UPLOAD_MESSAGES.get(exc.code, _UPLOAD_MESSAGES["not_pdf"]),
        ) from None
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    _notify_registered(ticket_id)
    return TicketAccepted(ticket_id=ticket_id, status="analyzing")


@router.get("/notifications/stream")
async def notification_stream(
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    _user: dict = Depends(get_current_user),
) -> StreamingResponse:
    return StreamingResponse(
        iter_sse(parse_last_event_id(last_event_id)),
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )


@router.post("/notifications/kpi-scan")
def kpi_scan(body: KpiScan, _user: dict = Depends(get_current_user)) -> dict:
    try:
        records = scan_kpi_thresholds(
            body.denial_rate_by_location,
            body.no_show_rate_by_location,
        )
    except KpiRejected as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_KPI_MESSAGES.get(exc.code, _KPI_MESSAGES["rate"]),
        ) from None
    return {"alerts": [record["data"] for record in records]}


@router.get("/tickets", response_model=TicketList)
def list_tickets(_user: dict = Depends(get_current_user)) -> TicketList:
    try:
        rows = rfp_service.list_tickets()
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    return TicketList(tickets=[TicketSummary(**row) for row in rows])


@router.get("/tickets/{ticket_id}", response_model=TicketDetail)
def get_ticket(ticket_id: str, _user: dict = Depends(get_current_user)) -> TicketDetail:
    try:
        row = rfp_service.get_ticket(ticket_id)
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That ticket was not found.")
    return TicketDetail(**row)


@router.post(
    "/tickets/{ticket_id}/reprocess",
    response_model=TicketAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def reprocess_ticket(ticket_id: str, _user: dict = Depends(get_current_user)) -> TicketAccepted:
    try:
        new_status = rfp_service.reprocess(ticket_id)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That ticket was not found.") from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This ticket cannot be run again from its current status.",
        ) from None
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    return TicketAccepted(ticket_id=ticket_id, status=new_status)


@router.post(
    "/tickets/{ticket_id}/draft",
    response_model=TicketAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def draft_ticket(ticket_id: str, _user: dict = Depends(get_current_user)) -> TicketAccepted:
    try:
        new_status = rfp_service.start_draft(ticket_id)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That ticket was not found.") from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This ticket is not ready for a proposal draft.",
        ) from None
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    return TicketAccepted(ticket_id=ticket_id, status=new_status)


_DECISION_MESSAGES = {
    "bad_action": "Choose approve, reject, or request changes.",
    "bad_department": "That department is not on this proposal.",
    "bad_number": "Capacity and population must be a whole number.",
    "bad_note": "The note must be 500 characters or fewer.",
    "not_waiting": "This ticket is not waiting for a department decision.",
    "not_interrupted": "That department is not waiting for a decision.",
    "iteration_limit": "That department reached the change limit. The proposal was not sent.",
    "not_approvable": "This ticket is not ready for department approval.",
}


@router.post(
    "/tickets/{ticket_id}/approval",
    response_model=TicketAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def start_approval(ticket_id: str, _user: dict = Depends(get_current_user)) -> TicketAccepted:
    try:
        new_status = rfp_service.start_approval(ticket_id)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That ticket was not found.") from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This ticket is not ready for department approval.",
        ) from None
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    return TicketAccepted(ticket_id=ticket_id, status=new_status)


@router.post(
    "/tickets/{ticket_id}/approval/{department_id}",
    response_model=TicketAccepted,
    status_code=status.HTTP_202_ACCEPTED,
)
def resume_approval(
    ticket_id: str,
    department_id: str,
    body: ApprovalDecision,
    _user: dict = Depends(get_current_user),
) -> TicketAccepted:
    from data.pipelines.rfp_approval.decisions import ApprovalRejected

    payload = body.model_dump(exclude_none=True)
    try:
        new_status = rfp_service.submit_decision(ticket_id, department_id, payload)
    except ApprovalRejected as exc:
        code = exc.code
        status_code = (
            status.HTTP_409_CONFLICT
            if code in {"not_waiting", "not_interrupted", "iteration_limit", "not_approvable"}
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(
            status_code=status_code,
            detail=_DECISION_MESSAGES.get(code, _DECISION_MESSAGES["bad_action"]),
        ) from None
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That ticket was not found.") from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This ticket is not ready for department approval.",
        ) from None
    except rfp_service.RfpDatabaseUnconfigured:
        raise _storage_unavailable() from None
    except rfp_service.RfpStorageError:
        raise _storage_unavailable() from None
    return TicketAccepted(ticket_id=ticket_id, status=new_status)
