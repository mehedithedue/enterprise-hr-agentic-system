from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import Select, select, update
from sqlalchemy.orm import Session, joinedload

from app import clock
from app.errors import AppError, invalid, not_found
from app.models import (
    Account,
    AuditResult,
    Employee,
    Holiday,
    LeaveAllowance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)
from app.services import audit
from app.services.employees import authorized_employee
from app.services.leave_days import count_working_days
from app.services.permissions import Action, Actor, Record, allowed_actions, authorize

USED = {LeaveStatus.APPROVED}
RESERVED = {LeaveStatus.SUBMITTED, LeaveStatus.PENDING_APPROVAL}
SICK_LEAVE_CAN_START = timedelta(days=7)

# The status table in docs/RULES.md, as far as it is built. Any other change is refused.
NEXT_STATUS = {
    LeaveStatus.DRAFT: {LeaveStatus.SUBMITTED},
    LeaveStatus.SUBMITTED: {LeaveStatus.PENDING_APPROVAL},
    LeaveStatus.PENDING_APPROVAL: {LeaveStatus.APPROVED, LeaveStatus.REJECTED},
}


@dataclass(frozen=True)
class LeaveBalance:
    leave_type: LeaveType
    allowance_days: int
    carried_days: int
    carried_expire_on: date | None
    used_days: int
    reserved_days: int
    remaining_days: int


@dataclass(frozen=True)
class YearBalance:
    year: int
    balances: list[LeaveBalance]
    holidays: Sequence[Holiday]


@dataclass(frozen=True)
class Problem:
    code: str
    message: str


@dataclass(frozen=True)
class LeaveCheck:
    working_days: int
    problems: list[Problem]

    @property
    def allowed(self) -> bool:
        return not self.problems


class LeaveService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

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
        return YearBalance(year, [self._balance(a) for a in allowances], holidays)

    def _balance(self, allowance: LeaveAllowance) -> LeaveBalance:
        requests = self._holding_days(allowance)
        used = sum(r.working_days for r in requests if r.status in USED)
        reserved = sum(r.working_days for r in requests if r.status in RESERVED)
        carried = allowance.carried_days
        expire_on = _carried_until(allowance.year) if carried else None
        if expire_on and clock.today() > expire_on:
            # Carried days are spent first, so only the ones nobody took in time are lost.
            carried = self._carried_in_time(allowance, _dates(requests))
        return LeaveBalance(
            leave_type=allowance.leave_type,
            allowance_days=allowance.allowance_days,
            carried_days=carried,
            carried_expire_on=expire_on,
            used_days=used,
            reserved_days=reserved,
            remaining_days=allowance.allowance_days + carried - used - reserved,
        )

    def _holding_days(self, allowance: LeaveAllowance) -> Sequence[LeaveRequest]:
        """The requests that use or reserve days from this allowance."""
        year = allowance.year
        return self._session.scalars(
            select(LeaveRequest).where(
                LeaveRequest.requester_id == allowance.employee_id,
                LeaveRequest.leave_type == allowance.leave_type,
                LeaveRequest.status.in_(USED | RESERVED),
                # A request never crosses a year end, so its first day decides its year.
                LeaveRequest.start_date.between(date(year, 1, 1), date(year, 12, 31)),
            )
        ).all()

    def _carried_in_time(
        self, allowance: LeaveAllowance, leave: Iterable[tuple[date, date]]
    ) -> int:
        """How many carried days this leave can use before they expire."""
        last = _carried_until(allowance.year)
        holidays = self._holidays()
        in_time = sum(count_working_days(start, min(end, last), holidays) for start, end in leave)
        return min(allowance.carried_days, in_time)

    def _holidays(self) -> set[date]:
        return set(self._session.scalars(select(Holiday.day)))

    # Checking

    def check(self, leave_type: LeaveType, start: date, end: date) -> LeaveCheck:
        """Whether the actor could ask for this leave, with every problem. Saves nothing."""
        me = self._actor.employee_id
        own = Record("leave_request", owner_id=me)
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_CREATE, own)
        if end < start:
            raise invalid({"end_date": "The last day can't be before the first day."})

        working_days = count_working_days(start, end, self._holidays())
        problems = []
        if leave_type is LeaveType.SICK:
            if start < clock.today() - SICK_LEAVE_CAN_START:
                message = "Sick leave can start up to 7 days ago."
                problems.append(Problem("date_in_past", message))
        elif start < clock.today():
            problems.append(Problem("date_in_past", "Leave can't start in the past."))
        if working_days == 0:
            message = "These dates are all weekends or holidays."
            problems.append(Problem("no_working_days", message))
        if overlap := self._overlap(start, end):
            dates = f"{_day(overlap.start_date)} to {_day(overlap.end_date)}"
            message = f"You already asked for leave from {dates}."
            problems.append(Problem("overlapping_request", message))
        if start.year != end.year:
            message = "Leave can't cross the end of the year. Make one request for each year."
            problems.append(Problem("crosses_year_end", message))
        elif leave_type is not LeaveType.UNPAID:
            problems += self._balance_problems(leave_type, start, end, working_days)
        return LeaveCheck(working_days, problems)

    def _overlap(self, start: date, end: date) -> LeaveRequest | None:
        return self._session.scalars(
            select(LeaveRequest)
            .where(
                LeaveRequest.requester_id == self._actor.employee_id,
                LeaveRequest.status.in_(USED | RESERVED),
                LeaveRequest.start_date <= end,
                LeaveRequest.end_date >= start,
            )
            .order_by(LeaveRequest.start_date)
        ).first()

    def _balance_problems(
        self, leave_type: LeaveType, start: date, end: date, working_days: int
    ) -> list[Problem]:
        allowance = self._allowance(self._actor.employee_id, leave_type, start.year)
        if allowance is None:
            message = f"There is no {leave_type} leave balance for {start.year} yet."
            return [Problem("insufficient_balance", message)]

        requests = self._holding_days(allowance)
        # Asked even before the carried days expire: they can't pay for leave after that date.
        carried = self._carried_in_time(allowance, [*_dates(requests), (start, end)])
        left = allowance.allowance_days + carried - sum(r.working_days for r in requests)
        if working_days <= left:
            return []
        left_text = f"{max(left, 0)} {leave_type} {'day' if left == 1 else 'days'} left"
        if carried == allowance.carried_days:
            message = f"You have {left_text} and this request needs {working_days}."
        else:
            message = (
                f"You have {left_text} for these dates and this request needs {working_days}. "
                "Days carried from last year only count for leave up to "
                f"{_day(_carried_until(start.year))}."
            )
        return [Problem("insufficient_balance", message)]

    def _allowance(
        self, employee_id: UUID, leave_type: LeaveType, year: int
    ) -> LeaveAllowance | None:
        return self._session.scalar(
            select(LeaveAllowance).where(
                LeaveAllowance.employee_id == employee_id,
                LeaveAllowance.leave_type == leave_type,
                LeaveAllowance.year == year,
            )
        )

    def _is_overdrawn(self, request: LeaveRequest) -> bool:
        """Whether the days no longer add up. The request's own days are already counted."""
        if request.leave_type is LeaveType.UNPAID:
            return False
        allowance = self._allowance(
            request.requester_id, request.leave_type, request.start_date.year
        )
        if allowance is None:
            return True
        requests = self._holding_days(allowance)
        carried = self._carried_in_time(allowance, _dates(requests))
        return sum(r.working_days for r in requests) > allowance.allowance_days + carried

    # Requests

    def create(
        self, leave_type: LeaveType, start: date, end: date, note: str | None = None
    ) -> LeaveRequest:
        """Prepares a draft. It holds no days and nobody else is asked anything yet."""
        request = LeaveRequest(
            requester_id=self._actor.employee_id,
            leave_type=leave_type,
            start_date=start,
            end_date=end,
            working_days=self._allowed_days(leave_type, start, end),
            note=(note or "").strip() or None,
            status=LeaveStatus.DRAFT,
        )
        self._session.add(request)
        self._session.flush()
        self._audit(request, Action.LEAVE_REQUEST_CREATE)
        self._session.commit()
        return request

    def submit(self, request_id: UUID, key: str) -> LeaveRequest:
        """Sends a draft to the approver. The same key again returns the first result."""
        self._wait_for_my_turn()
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
            request.working_days = self._allowed_days(
                request.leave_type, request.start_date, request.end_date
            )
        _move(request, LeaveStatus.SUBMITTED)
        request.idempotency_key = key
        request.submitted_at = datetime.now(UTC)
        if approver := self._choose_approver():
            request.approver = approver
            _move(request, LeaveStatus.PENDING_APPROVAL)
        self._audit(request, "leave_request.submit", reason=request.status)
        self._session.commit()
        return request

    def decide(self, request_id: UUID, approve: bool, comment: str | None = None) -> LeaveRequest:
        """Records the approver's answer. Only a screen calls this: the assistant has no such tool.
        See docs/adr/0002-managers-decide-outside-the-chat.md."""
        # A write, so a second answer at the same moment waits and then finds the first one.
        this = LeaveRequest.id == request_id
        self._session.execute(update(LeaveRequest).where(this).values(status=LeaveRequest.status))
        request = self._authorized_request(Action.LEAVE_REQUEST_DECIDE, request_id)
        waiting = request.status is LeaveStatus.PENDING_APPROVAL
        if approve and waiting and self._is_overdrawn(request):
            message = f"{request.requester.name} no longer has enough days for this request."
            raise AppError(422, "insufficient_balance", message)
        _move(request, LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED)
        request.decided_by_id = self._actor.employee_id
        request.decided_at = datetime.now(UTC)
        request.decision_comment = (comment or "").strip() or None
        self._audit(request, Action.LEAVE_REQUEST_DECIDE, reason=request.status)
        self._session.commit()
        return request

    def list_own(self) -> Sequence[LeaveRequest]:
        """What the actor asked for, latest leave first. Drafts were never sent, so not those."""
        me = self._actor.employee_id
        own = Record("leave_request", owner_id=me)
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_READ, own)
        return self._session.scalars(
            _with_people()
            .where(LeaveRequest.requester_id == me, LeaveRequest.status != LeaveStatus.DRAFT)
            .order_by(LeaveRequest.start_date.desc())
        ).all()

    def list_assigned(self) -> Sequence[LeaveRequest]:
        """What is waiting for the actor's decision, soonest leave first."""
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_DECIDE)
        return self._session.scalars(
            _with_people()
            .where(
                LeaveRequest.approver_id == self._actor.employee_id,
                LeaveRequest.status == LeaveStatus.PENDING_APPROVAL,
            )
            .order_by(LeaveRequest.start_date)
        ).all()

    def get(self, request_id: UUID) -> LeaveRequest:
        return self._authorized_request(Action.LEAVE_REQUEST_READ, request_id)

    def _authorized_request(self, action: Action, request_id: UUID) -> LeaveRequest:
        request = self._session.get(LeaveRequest, request_id)
        # Asked even when nothing has this ID, so a wrong guess looks the same and is audited too.
        record = Record("leave_request", id=request_id)
        if request:
            record = Record(
                "leave_request",
                id=request.id,
                owner_id=request.requester_id,
                manager_id=request.requester.manager_id,
                approver_id=request.approver_id,
            )
        authorize(self._session, self._actor, action, record)
        if request is None:
            raise not_found()
        return request

    def _allowed_days(self, leave_type: LeaveType, start: date, end: date) -> int:
        check = self.check(leave_type, start, end)
        if check.problems:
            message = " ".join(problem.message for problem in check.problems)
            raise AppError(422, check.problems[0].code, message)
        return check.working_days

    def _wait_for_my_turn(self) -> None:
        """Without this, two requests sent at the same moment could both spend the last day.

        It writes a person's own name back, because a write makes the next one wait for our
        commit, in SQLite and in PostgreSQL. It comes first, so what we read after it is current.
        """
        me = Employee.id == self._actor.employee_id
        self._session.execute(update(Employee).where(me).values(name=Employee.name))

    def _choose_approver(self) -> Employee | None:
        manager = self._session.get_one(Employee, self._actor.employee_id).manager
        if manager is None:
            return None
        backup = (
            self._session.get(Employee, manager.backup_approver_id)
            if manager.backup_approver_id
            else None
        )
        return next((p for p in (manager, backup) if p and self._can_decide(p)), None)

    def _can_decide(self, person: Employee) -> bool:
        if person.id == self._actor.employee_id:
            return False
        account = self._session.scalar(
            select(Account).where(Account.employee_id == person.id, Account.active)
        )
        if not account or Action.LEAVE_REQUEST_DECIDE not in allowed_actions(account.role):
            return False
        today = clock.today()
        away = self._session.scalar(
            select(LeaveRequest.id).where(
                LeaveRequest.requester_id == person.id,
                LeaveRequest.status == LeaveStatus.APPROVED,
                LeaveRequest.start_date <= today,
                LeaveRequest.end_date >= today,
            )
        )
        return away is None

    def _audit(self, request: LeaveRequest, action: str, reason: str | None = None) -> None:
        audit.add(
            self._session,
            action,
            AuditResult.ALLOWED,
            actor_id=self._actor.employee_id,
            record_type="leave_request",
            record_id=request.id,
            reason=reason,
        )


def _with_people() -> Select[tuple[LeaveRequest]]:
    return select(LeaveRequest).options(
        joinedload(LeaveRequest.requester),
        joinedload(LeaveRequest.approver),
        joinedload(LeaveRequest.decided_by),
    )


def _move(request: LeaveRequest, status: LeaveStatus) -> None:
    """The only place that changes a status."""
    if status not in NEXT_STATUS.get(request.status, set()):
        message = "This request has already moved on. Reload the page to see it."
        raise AppError(409, "invalid_status_change", message)
    request.status = status


def _carried_until(year: int) -> date:
    return date(year, 3, 31)


def _dates(requests: Iterable[LeaveRequest]) -> list[tuple[date, date]]:
    return [(r.start_date, r.end_date) for r in requests]


def _day(day: date) -> str:
    return f"{day:%B} {day.day}"
