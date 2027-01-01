"""The leave rules themselves: statuses, balances, dates and approvers.

Nothing here knows who is signed in or checks a permission, so routes and tools never call it.
They call LeaveService or LeaveDecisionService, which ask first.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.errors import AppError
from app.models import (
    Account,
    Employee,
    Holiday,
    LeaveAllowance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)
from app.services.leave_days import count_working_days
from app.services.permissions import Action, allowed_actions

USED = {LeaveStatus.APPROVED}
RESERVED = {LeaveStatus.SUBMITTED, LeaveStatus.PENDING_APPROVAL}
SICK_LEAVE_CAN_START = timedelta(days=7)

# The status table in docs/RULES.md. Any other change is refused.
NEXT_STATUS = {
    LeaveStatus.DRAFT: {LeaveStatus.SUBMITTED, LeaveStatus.WITHDRAWN},
    LeaveStatus.SUBMITTED: {LeaveStatus.PENDING_APPROVAL, LeaveStatus.WITHDRAWN},
    LeaveStatus.PENDING_APPROVAL: {
        LeaveStatus.APPROVED,
        LeaveStatus.REJECTED,
        LeaveStatus.WITHDRAWN,
    },
    LeaveStatus.APPROVED: {LeaveStatus.WITHDRAWN, LeaveStatus.REJECTED},
    LeaveStatus.REJECTED: {LeaveStatus.APPROVED},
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

    def require(self) -> int:
        """The working days, or a refusal that lists every problem."""
        if self.problems:
            message = " ".join(problem.message for problem in self.problems)
            raise AppError(422, self.problems[0].code, message)
        return self.working_days


def can_move(request: LeaveRequest, status: LeaveStatus) -> bool:
    return status in NEXT_STATUS.get(request.status, set())


def move(request: LeaveRequest, status: LeaveStatus) -> None:
    """The only place that changes a status."""
    if not can_move(request, status):
        raise moved_on()
    request.status = status


def moved_on() -> AppError:
    message = "This request has already moved on. Reload the page to see it."
    return AppError(409, "invalid_status_change", message)


def has_started(request: LeaveRequest) -> bool:
    return request.start_date <= clock.today()


def stop_if_started(request: LeaveRequest, result: str) -> None:
    if has_started(request):
        message = f"The leave from {day(request.start_date)} has already started, {result}."
        raise AppError(409, "leave_started", message)


def replaced_leave(request: LeaveRequest) -> LeaveRequest | None:
    """The approved leave that still stands while these new dates wait for a decision."""
    old = request.replaces
    return old if old and old.status is LeaveStatus.APPROVED else None


def day(when: date) -> str:
    return f"{when:%B} {when.day}"


def day_range(first: date, last: date) -> str:
    return day(first) if first == last else f"{day(first)} to {day(last)}"


class LeaveRules:
    def __init__(self, session: Session) -> None:
        self._session = session

    # Days

    def balance(self, allowance: LeaveAllowance) -> LeaveBalance:
        approved = self._requests(allowance, USED)
        holding = self._holding_days(allowance)
        used = sum(r.working_days for r in approved)
        reserved = sum(r.working_days for r in holding) - used
        carried = allowance.carried_days
        expire_on = _carried_until(allowance.year) if carried else None
        if expire_on and clock.today() > expire_on:
            # Carried days are spent first, so only the ones nobody took in time are lost.
            carried = self._carried_in_time(allowance, _dates(holding))
        return LeaveBalance(
            leave_type=allowance.leave_type,
            allowance_days=allowance.allowance_days,
            carried_days=carried,
            carried_expire_on=expire_on,
            used_days=used,
            reserved_days=reserved,
            remaining_days=allowance.allowance_days + carried - used - reserved,
        )

    def is_overdrawn(self, request: LeaveRequest) -> bool:
        """Whether the days no longer add up. The request's own days are already counted."""
        if request.leave_type is LeaveType.UNPAID:
            return False
        allowance = self._allowance(
            request.requester_id, request.leave_type, request.start_date.year
        )
        if allowance is None:
            return True
        holding = self._holding_days(allowance, replaced_leave(request))
        carried = self._carried_in_time(allowance, _dates(holding))
        return sum(r.working_days for r in holding) > allowance.allowance_days + carried

    def _requests(
        self, allowance: LeaveAllowance, statuses: set[LeaveStatus]
    ) -> Sequence[LeaveRequest]:
        year = allowance.year
        return self._session.scalars(
            select(LeaveRequest).where(
                LeaveRequest.requester_id == allowance.employee_id,
                LeaveRequest.leave_type == allowance.leave_type,
                LeaveRequest.status.in_(statuses),
                # A request never crosses a year end, so its first day decides its year.
                LeaveRequest.start_date.between(date(year, 1, 1), date(year, 12, 31)),
            )
        ).all()

    def _holding_days(
        self, allowance: LeaveAllowance, without: LeaveRequest | None = None
    ) -> list[LeaveRequest]:
        """The requests that use or reserve days from this allowance."""
        holding = {r.id: r for r in self._requests(allowance, USED | RESERVED) if r is not without}
        for change in list(holding.values()):
            old = holding.get(change.replaces_id) if change.replaces_id else None
            if old and change.status in RESERVED:
                # Only one of the two will happen, so only the longer one holds days.
                del holding[(old if change.working_days >= old.working_days else change).id]
        return list(holding.values())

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

    # Checking

    def check(
        self,
        requester: Employee,
        leave_type: LeaveType,
        start: date,
        end: date,
        *,
        replaces: LeaveRequest | None = None,
        name: str | None = None,
    ) -> LeaveCheck:
        """Every problem with this leave at once. `name` is for messages that someone else reads."""
        working_days = count_working_days(start, end, self._holidays())
        problems = []
        if replaces and (reason := self.why_not_changeable(replaces)):
            problems.append(Problem("cannot_change", reason))
        elif replaces and (start, end) == (replaces.start_date, replaces.end_date):
            problems.append(Problem("cannot_change", "These are the dates you already have."))
        if leave_type is LeaveType.SICK:
            if start < clock.today() - SICK_LEAVE_CAN_START:
                message = "Sick leave can start up to 7 days ago."
                problems.append(Problem("date_in_past", message))
        elif start < clock.today():
            problems.append(Problem("date_in_past", "Leave can't start in the past."))
        if working_days == 0:
            message = "These dates are all weekends or holidays."
            problems.append(Problem("no_working_days", message))
        if overlap := self._overlap(requester, start, end, replaces):
            dates = f"{day(overlap.start_date)} to {day(overlap.end_date)}"
            message = f"{name or 'You'} already asked for leave from {dates}."
            problems.append(Problem("overlapping_request", message))
        if start.year != end.year:
            message = "Leave can't cross the end of the year. Make one request for each year."
            problems.append(Problem("crosses_year_end", message))
        elif leave_type is not LeaveType.UNPAID:
            allowance = self._allowance(requester.id, leave_type, start.year)
            if allowance is None:
                message = f"There is no {leave_type} leave balance for {start.year} yet."
                problems.append(Problem("insufficient_balance", message))
            elif short := self._shortage(allowance, start, end, working_days, replaces, name):
                problems.append(short)
        return LeaveCheck(working_days, problems)

    def why_not_changeable(self, old: LeaveRequest) -> str | None:
        """Why this request can't get other dates, or nothing when it can."""
        if old.status not in USED | RESERVED:
            return "This request can't be changed any more."
        if old.status is LeaveStatus.APPROVED and has_started(old):
            return "This leave has already started, so its dates can't change."
        if old.status in RESERVED and replaced_leave(old):
            return "This is already a change of dates. Withdraw it first, then choose other dates."
        waiting = select(LeaveRequest.id).where(
            LeaveRequest.replaces_id == old.id, LeaveRequest.status.in_(RESERVED)
        )
        if self._session.scalar(waiting):
            return "You already asked for other dates for this leave."
        return None

    def _overlap(
        self, requester: Employee, start: date, end: date, without: LeaveRequest | None
    ) -> LeaveRequest | None:
        overlaps = select(LeaveRequest).where(
            LeaveRequest.requester_id == requester.id,
            LeaveRequest.status.in_(USED | RESERVED),
            LeaveRequest.start_date <= end,
            LeaveRequest.end_date >= start,
        )
        if without:
            overlaps = overlaps.where(LeaveRequest.id != without.id)
        return self._session.scalars(overlaps.order_by(LeaveRequest.start_date)).first()

    def _shortage(
        self,
        allowance: LeaveAllowance,
        start: date,
        end: date,
        working_days: int,
        replaces: LeaveRequest | None,
        name: str | None,
    ) -> Problem | None:
        holding = self._holding_days(allowance, replaces)
        # Asked even before the carried days expire: they can't pay for leave after that date.
        carried = self._carried_in_time(allowance, [*_dates(holding), (start, end)])
        left = allowance.allowance_days + carried - sum(r.working_days for r in holding)
        if working_days <= left:
            return None
        have = f"{name} has" if name else "You have"
        days = "day" if left == 1 else "days"
        left_text = f"{have} {max(left, 0)} {allowance.leave_type} {days} left"
        if carried == allowance.carried_days:
            message = f"{left_text} and this request needs {working_days}."
        else:
            message = (
                f"{left_text} for these dates and this request needs {working_days}. "
                "Days carried from last year only count for leave up to "
                f"{day(_carried_until(allowance.year))}."
            )
        return Problem("insufficient_balance", message)

    # Approvers

    def approver_for(self, requester: Employee) -> Employee | None:
        """The manager, or the manager's backup."""
        manager = requester.manager
        if manager is None:
            return None
        backup = (
            self._session.get(Employee, manager.backup_approver_id)
            if manager.backup_approver_id
            else None
        )
        return next((p for p in (manager, backup) if p and self.can_decide(p, requester)), None)

    def possible_approvers(self, requester: Employee) -> list[Employee]:
        people = self._session.scalars(select(Employee).order_by(Employee.name))
        return [person for person in people if self.can_decide(person, requester)]

    def can_decide(self, person: Employee, requester: Employee) -> bool:
        if person.id == requester.id:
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


def _carried_until(year: int) -> date:
    return date(year, 3, 31)


def _dates(requests: Iterable[LeaveRequest]) -> list[tuple[date, date]]:
    return [(r.start_date, r.end_date) for r in requests]
