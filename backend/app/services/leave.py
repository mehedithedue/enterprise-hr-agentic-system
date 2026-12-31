from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.models import Holiday, LeaveAllowance, LeaveRequest, LeaveStatus, LeaveType
from app.services.employees import authorized_employee
from app.services.leave_days import count_working_days
from app.services.permissions import Action, Actor

USED = {LeaveStatus.APPROVED}
RESERVED = {LeaveStatus.SUBMITTED, LeaveStatus.PENDING_APPROVAL}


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


class LeaveService:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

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
        # A request never crosses a year end, so its first day decides which year it belongs to.
        requests = self._session.scalars(
            select(LeaveRequest).where(
                LeaveRequest.requester_id == employee_id,
                LeaveRequest.status.in_(USED | RESERVED),
                LeaveRequest.start_date.between(date(year, 1, 1), date(year, 12, 31)),
            )
        ).all()
        return YearBalance(
            year,
            [
                self._balance(a, [r for r in requests if r.leave_type is a.leave_type])
                for a in allowances
            ],
        )

    def _balance(self, allowance: LeaveAllowance, requests: Sequence[LeaveRequest]) -> LeaveBalance:
        used = sum(r.working_days for r in requests if r.status in USED)
        reserved = sum(r.working_days for r in requests if r.status in RESERVED)
        carried = allowance.carried_days
        expire_on = date(allowance.year, 3, 31) if carried else None
        if expire_on and clock.today() > expire_on:
            # Carried days are spent first, so only the ones nobody took in time are lost.
            carried = min(carried, self._days_until(expire_on, requests))
        return LeaveBalance(
            leave_type=allowance.leave_type,
            allowance_days=allowance.allowance_days,
            carried_days=carried,
            carried_expire_on=expire_on,
            used_days=used,
            reserved_days=reserved,
            remaining_days=allowance.allowance_days + carried - used - reserved,
        )

    def _days_until(self, last: date, requests: Sequence[LeaveRequest]) -> int:
        holidays = set(self._session.scalars(select(Holiday.day)))
        return sum(
            count_working_days(r.start_date, min(r.end_date, last), holidays) for r in requests
        )
