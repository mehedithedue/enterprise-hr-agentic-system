from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from uuid import UUID

from sqlalchemy import select

from app import clock
from app.errors import invalid
from app.models import (
    Employee,
    Holiday,
    LeaveAllowance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)
from app.services.employees import authorized_employee
from app.services.leave_requests import LeaveRequests, with_people
from app.services.leave_rules import (
    RESERVED,
    USED,
    LeaveBalance,
    LeaveCheck,
    day_range,
    move,
    stop_if_started,
)
from app.services.permissions import Action, Record, authorize


@dataclass(frozen=True)
class YearBalance:
    year: int
    balances: list[LeaveBalance]
    holidays: Sequence[Holiday]


class LeaveService(LeaveRequests):
    """What people do with their own leave, and reading leave.

    Deciding is in LeaveDecisionService. The assistant's tools get only this class, so there is
    nothing here that could approve a request.
    """

    # Balance

    def get_own_balance(self, year: int | None = None) -> YearBalance:
        return self.get_balance(self._actor.employee_id, year)

    def get_balance(self, employee_id: UUID, year: int | None = None) -> YearBalance:
        """Without a year, the one we are in."""
        authorized_employee(self._session, self._actor, Action.LEAVE_BALANCE_READ, employee_id)
        year = year or clock.today().year
        allowances = self._session.scalars(
            select(LeaveAllowance)
            .where(LeaveAllowance.employee_id == employee_id, LeaveAllowance.year == year)
            .order_by(LeaveAllowance.leave_type)
        ).all()
        holidays = self._session.scalars(
            select(Holiday)
            .where(Holiday.day.between(date(year, 1, 1), date(year, 12, 31)))
            .order_by(Holiday.day)
        ).all()
        return YearBalance(year, [self._rules.balance(a) for a in allowances], holidays)

    # Asking

    def check(
        self, leave_type: LeaveType, start: date, end: date, replaces_id: UUID | None = None
    ) -> LeaveCheck:
        """Whether the actor could ask for this leave, with every problem. Saves nothing.

        With `replaces_id` it checks new dates for that request."""
        own = Record("leave_request", owner_id=self._actor.employee_id)
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_CREATE, own)
        replaces = None
        if replaces_id:
            replaces = self._authorized_request(Action.LEAVE_REQUEST_CHANGE_DATES, replaces_id)
            if leave_type is not replaces.leave_type:
                message = "Only the dates can change. For another type, make a new request."
                raise invalid({"leave_type": message})
        if end < start:
            raise invalid({"end_date": "The last day can't be before the first day."})
        return self._rules.check(self._me(), leave_type, start, end, replaces=replaces)

    def create(
        self,
        leave_type: LeaveType,
        start: date,
        end: date,
        note: str | None = None,
        replaces_id: UUID | None = None,
    ) -> LeaveRequest:
        """Prepares a draft. It holds no days and nobody else is asked anything yet."""
        request = LeaveRequest(
            requester_id=self._actor.employee_id,
            leave_type=leave_type,
            start_date=start,
            end_date=end,
            working_days=self.check(leave_type, start, end, replaces_id).require(),
            note=(note or "").strip() or None,
            status=LeaveStatus.DRAFT,
            replaces_id=replaces_id,
        )
        self._session.add(request)
        self._session.flush()
        self._audit(request, Action.LEAVE_REQUEST_CREATE)
        self._session.commit()
        return request

    def submit(self, request_id: UUID, key: str) -> LeaveRequest:
        """Sends a draft to the approver. The same key again returns the first result."""
        self._wait_for_turn(request_id)
        request = self._authorized_request(Action.LEAVE_REQUEST_CREATE, request_id)
        already_sent = self._session.scalar(
            select(LeaveRequest).where(
                LeaveRequest.requester_id == self._actor.employee_id,
                LeaveRequest.idempotency_key == key,
            )
        )
        if already_sent:
            return already_sent

        if request.status is LeaveStatus.DRAFT:
            # Again, because days may have been booked or passed since the draft was made. It must
            # come before the new status, or the request would overlap with itself.
            request.working_days = self.check(
                request.leave_type, request.start_date, request.end_date, request.replaces_id
            ).require()
        move(request, LeaveStatus.SUBMITTED)
        request.idempotency_key = key
        request.submitted_at = datetime.now(UTC)
        if (old := request.replaces) and old.status in RESERVED:
            # Approved leave stands until the new dates are approved. Waiting leave doesn't.
            move(old, LeaveStatus.WITHDRAWN)
            self._audit(old, Action.LEAVE_REQUEST_WITHDRAW, reason="replaced by new dates")
        if approver := self._rules.approver_for(request.requester):
            request.approver = approver
            move(request, LeaveStatus.PENDING_APPROVAL)
            self._tell_approver_of_new(request)
        self._audit(request, "leave_request.submit", reason=request.status)
        self._session.commit()
        return request

    def withdraw(self, request_id: UUID) -> LeaveRequest:
        """Takes back a request, or approved leave that hasn't started."""
        self._wait_for_turn(request_id)
        request = self._authorized_request(Action.LEAVE_REQUEST_WITHDRAW, request_id)
        before = request.status
        if before is LeaveStatus.APPROVED:
            stop_if_started(request, "so it can't be withdrawn")
        move(request, LeaveStatus.WITHDRAWN)
        self._audit(request, Action.LEAVE_REQUEST_WITHDRAW, reason=f"was {before}")
        dates = day_range(request.start_date, request.end_date)
        text = f"{request.requester.name} withdrew their {request.leave_type} leave, {dates}."
        self._tell(request.approver, text)
        self._session.commit()
        return request

    # Reading

    def get(self, request_id: UUID) -> LeaveRequest:
        return self._authorized_request(Action.LEAVE_REQUEST_READ, request_id)

    def list_own(self) -> Sequence[LeaveRequest]:
        """What the actor asked for, latest leave first. Drafts were never sent, so not those."""
        me = self._actor.employee_id
        own = Record("leave_request", owner_id=me)
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_READ, own)
        return self._session.scalars(
            with_people()
            .where(LeaveRequest.requester_id == me, LeaveRequest.status != LeaveStatus.DRAFT)
            .order_by(LeaveRequest.start_date.desc())
        ).all()

    def list_team(self) -> Sequence[LeaveRequest]:
        """Waiting and approved leave of direct reports that isn't over, soonest first."""
        me = self._actor.employee_id
        report = Record("leave_request", manager_id=me)
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_READ, report)
        return self._session.scalars(
            with_people()
            .where(
                LeaveRequest.requester_id.in_(select(Employee.id).where(Employee.manager_id == me)),
                LeaveRequest.status.in_(USED | RESERVED),
                LeaveRequest.end_date >= clock.today(),
            )
            .order_by(LeaveRequest.start_date)
        ).all()

    def list_all(self) -> Sequence[LeaveRequest]:
        """Everyone's sent requests, latest leave first."""
        # Nobody's request: only a role that may read all of them is allowed.
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_READ, Record("leave_request"))
        return self._session.scalars(
            with_people()
            .where(LeaveRequest.status != LeaveStatus.DRAFT)
            .order_by(LeaveRequest.start_date.desc(), LeaveRequest.created_at.desc())
        ).all()

    def _me(self) -> Employee:
        return self._session.get_one(Employee, self._actor.employee_id)
