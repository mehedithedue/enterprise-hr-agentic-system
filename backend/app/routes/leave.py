from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from pydantic import Field

from app.models import LeaveRequest, LeaveStatus, LeaveType
from app.routes.dependencies import CurrentActor, Database, Input, Output
from app.services.leave import LeaveService

router = APIRouter(prefix="/api", tags=["Leave"])

Year = Annotated[int | None, Query(ge=2000, le=2100)]
LeaveDay = Annotated[date, Field(ge=date(2000, 1, 1), le=date(2100, 12, 31))]
IdempotencyKey = Annotated[str, Header(min_length=1, max_length=100)]


class HolidayOut(Output):
    day: date
    name: str


class LeaveBalanceOut(Output):
    leave_type: LeaveType
    allowance_days: int
    carried_days: int
    carried_expire_on: date | None
    used_days: int
    reserved_days: int
    remaining_days: int


class YearBalanceOut(Output):
    year: int
    balances: list[LeaveBalanceOut]
    holidays: list[HolidayOut]


class LeaveDates(Input):
    leave_type: LeaveType
    start_date: LeaveDay
    end_date: LeaveDay


class NewLeaveRequest(LeaveDates):
    note: str | None = Field(default=None, max_length=500)


class LeaveDecision(Input):
    decision: Literal["approved", "rejected"]
    comment: str | None = Field(default=None, max_length=500)


class ProblemOut(Output):
    code: str
    message: str


class LeaveCheckOut(Output):
    working_days: int
    allowed: bool
    problems: list[ProblemOut]


class PersonOut(Output):
    id: UUID
    name: str


class LeaveDecisionOut(Output):
    decided_by: PersonOut
    decided_at: datetime
    comment: str | None
    is_override: bool


class LeaveRequestOut(Output):
    id: UUID
    status: LeaveStatus
    leave_type: LeaveType
    start_date: date
    end_date: date
    working_days: int
    note: str | None
    requester: PersonOut
    approver: PersonOut | None
    decision: LeaveDecisionOut | None
    submitted_at: datetime | None


class LeaveRequestList(Output):
    items: list[LeaveRequestOut]
    next_cursor: str | None = None


def leave_service(session: Database, actor: CurrentActor) -> LeaveService:
    return LeaveService(session, actor)


Leave = Annotated[LeaveService, Depends(leave_service)]


def _out(request: LeaveRequest) -> LeaveRequestOut:
    decision = None
    if request.decided_by and request.decided_at:
        decision = LeaveDecisionOut(
            decided_by=PersonOut.model_validate(request.decided_by),
            decided_at=request.decided_at,
            comment=request.decision_comment,
            is_override=request.is_override,
        )
    return LeaveRequestOut(
        id=request.id,
        status=request.status,
        leave_type=request.leave_type,
        start_date=request.start_date,
        end_date=request.end_date,
        working_days=request.working_days,
        note=request.note,
        requester=PersonOut.model_validate(request.requester),
        approver=PersonOut.model_validate(request.approver) if request.approver else None,
        decision=decision,
        submitted_at=request.submitted_at,
    )


@router.get("/me/leave-balance")
def get_my_leave_balance(leave: Leave, year: Year = None) -> YearBalanceOut:
    return YearBalanceOut.model_validate(leave.get_own_balance(year))


@router.get("/employees/{employee_id}/leave-balance")
def get_employee_leave_balance(
    employee_id: UUID, leave: Leave, year: Year = None
) -> YearBalanceOut:
    return YearBalanceOut.model_validate(leave.get_balance(employee_id, year))


@router.post("/leave-requests/check")
def post_leave_check(asked: LeaveDates, leave: Leave) -> LeaveCheckOut:
    return LeaveCheckOut.model_validate(
        leave.check(asked.leave_type, asked.start_date, asked.end_date)
    )


@router.post("/leave-requests", status_code=201)
def post_leave_request(new: NewLeaveRequest, leave: Leave) -> LeaveRequestOut:
    return _out(leave.create(new.leave_type, new.start_date, new.end_date, new.note))


@router.get("/leave-requests")
def get_leave_requests(leave: Leave, scope: Literal["own", "assigned"] = "own") -> LeaveRequestList:
    requests = leave.list_own() if scope == "own" else leave.list_assigned()
    return LeaveRequestList(items=[_out(request) for request in requests])


@router.get("/leave-requests/{request_id}")
def get_leave_request(request_id: UUID, leave: Leave) -> LeaveRequestOut:
    return _out(leave.get(request_id))


@router.post("/leave-requests/{request_id}/submit")
def post_leave_submit(
    request_id: UUID, leave: Leave, idempotency_key: IdempotencyKey
) -> LeaveRequestOut:
    return _out(leave.submit(request_id, idempotency_key))


@router.post("/leave-requests/{request_id}/decision")
def post_leave_decision(request_id: UUID, answer: LeaveDecision, leave: Leave) -> LeaveRequestOut:
    return _out(leave.decide(request_id, answer.decision == "approved", answer.comment))
