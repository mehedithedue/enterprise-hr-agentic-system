from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from pydantic import Field

from app.models import LeaveRequest, LeaveStatus, LeaveType
from app.routes.dependencies import CurrentActor, Database, Input, Output, PersonOut
from app.services.leave import LeaveService
from app.services.leave_decisions import LeaveDecisionService
from app.services.leave_requests import LeaveRequests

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
    replaces_id: UUID | None = None


class NewLeaveRequest(LeaveDates):
    note: str | None = Field(default=None, max_length=500)


class LeaveDecision(Input):
    decision: Literal["approved", "rejected"]
    comment: str | None = Field(default=None, max_length=500)


class LeaveOverride(Input):
    decision: Literal["approved", "rejected"]
    reason: str = Field(max_length=500)


class ApproverChoice(Input):
    approver_id: UUID


class ProblemOut(Output):
    code: str
    message: str


class LeaveCheckOut(Output):
    working_days: int
    allowed: bool
    problems: list[ProblemOut]


class LeaveDecisionOut(Output):
    decided_by: PersonOut
    decided_at: datetime
    comment: str | None
    is_override: bool


class ReplacedLeaveOut(Output):
    id: UUID
    start_date: date
    end_date: date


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
    replaces: ReplacedLeaveOut | None
    decision: LeaveDecisionOut | None
    actions: list[str]
    submitted_at: datetime | None


class LeaveRequestList(Output):
    items: list[LeaveRequestOut]
    next_cursor: str | None = None


class ApproverList(Output):
    items: list[PersonOut]
    next_cursor: str | None = None


def leave_service(session: Database, actor: CurrentActor) -> LeaveService:
    return LeaveService(session, actor)


def leave_decision_service(session: Database, actor: CurrentActor) -> LeaveDecisionService:
    return LeaveDecisionService(session, actor)


Leave = Annotated[LeaveService, Depends(leave_service)]
Decisions = Annotated[LeaveDecisionService, Depends(leave_decision_service)]


def _out(request: LeaveRequest, service: LeaveRequests) -> LeaveRequestOut:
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
        replaces=ReplacedLeaveOut.model_validate(request.replaces) if request.replaces else None,
        decision=decision,
        actions=service.actions(request),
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
        leave.check(asked.leave_type, asked.start_date, asked.end_date, asked.replaces_id)
    )


@router.post("/leave-requests", status_code=201)
def post_leave_request(new: NewLeaveRequest, leave: Leave) -> LeaveRequestOut:
    return _out(
        leave.create(new.leave_type, new.start_date, new.end_date, new.note, new.replaces_id), leave
    )


@router.get("/leave-requests")
def get_leave_requests(
    leave: Leave,
    decisions: Decisions,
    scope: Literal["own", "team", "assigned", "all"] = "own",
) -> LeaveRequestList:
    lists = {
        "own": leave.list_own,
        "team": leave.list_team,
        "assigned": decisions.list_assigned,
        "all": leave.list_all,
    }
    return LeaveRequestList(items=[_out(request, leave) for request in lists[scope]()])


@router.get("/leave-requests/{request_id}")
def get_leave_request(request_id: UUID, leave: Leave) -> LeaveRequestOut:
    return _out(leave.get(request_id), leave)


@router.post("/leave-requests/{request_id}/submit")
def post_leave_submit(
    request_id: UUID, leave: Leave, idempotency_key: IdempotencyKey
) -> LeaveRequestOut:
    return _out(leave.submit(request_id, idempotency_key), leave)


@router.post("/leave-requests/{request_id}/withdraw")
def post_leave_withdraw(request_id: UUID, leave: Leave) -> LeaveRequestOut:
    return _out(leave.withdraw(request_id), leave)


@router.post("/leave-requests/{request_id}/decision")
def post_leave_decision(
    request_id: UUID, answer: LeaveDecision, decisions: Decisions
) -> LeaveRequestOut:
    approve = answer.decision == "approved"
    return _out(decisions.decide(request_id, approve, answer.comment), decisions)


@router.get("/leave-requests/{request_id}/approvers")
def get_leave_approvers(request_id: UUID, decisions: Decisions) -> ApproverList:
    people = decisions.list_approvers(request_id)
    return ApproverList(items=[PersonOut.model_validate(person) for person in people])


@router.post("/leave-requests/{request_id}/approver")
def post_leave_approver(
    request_id: UUID, choice: ApproverChoice, decisions: Decisions
) -> LeaveRequestOut:
    return _out(decisions.assign_approver(request_id, choice.approver_id), decisions)


@router.post("/leave-requests/{request_id}/override")
def post_leave_override(
    request_id: UUID, answer: LeaveOverride, decisions: Decisions
) -> LeaveRequestOut:
    approve = answer.decision == "approved"
    return _out(decisions.override(request_id, approve, answer.reason), decisions)
