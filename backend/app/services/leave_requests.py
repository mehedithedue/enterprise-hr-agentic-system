"""What LeaveService and LeaveDecisionService share."""

from uuid import UUID

from sqlalchemy import Select, select, update
from sqlalchemy.orm import Session, joinedload

from app.errors import not_found
from app.models import AuditResult, Employee, LeaveRequest, LeaveStatus
from app.services import audit, notifications
from app.services.leave_rules import (
    LeaveRules,
    can_move,
    day_range,
    has_started,
)
from app.services.permissions import Action, Actor, Decision, Record, authorize, decide


class LeaveRequests:
    """Everything here is done as `actor`. No method takes the current user."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor
        self._rules = LeaveRules(session)

    def actions(self, request: LeaveRequest) -> list[str]:
        """What the actor can do with this request now, so a screen knows which buttons to show.
        Every method checks again."""
        record = _record(request)

        def may(action: Action) -> bool:
            return decide(self._actor, action, record) is Decision.ALLOWED

        waiting = request.status is LeaveStatus.PENDING_APPROVAL
        over = request.status in (LeaveStatus.APPROVED, LeaveStatus.REJECTED) and has_started(
            request
        )
        possible = {
            "withdraw": may(Action.LEAVE_REQUEST_WITHDRAW)
            and can_move(request, LeaveStatus.WITHDRAWN)
            and not over,
            "change_dates": may(Action.LEAVE_REQUEST_CHANGE_DATES)
            and self._rules.why_not_changeable(request) is None,
            "decide": may(Action.LEAVE_REQUEST_DECIDE) and waiting,
            "assign_approver": may(Action.LEAVE_REQUEST_ASSIGN_APPROVER)
            and request.status is LeaveStatus.SUBMITTED,
            "override_approve": may(Action.LEAVE_REQUEST_OVERRIDE)
            and can_move(request, LeaveStatus.APPROVED)
            and not over,
            "override_reject": may(Action.LEAVE_REQUEST_OVERRIDE)
            and can_move(request, LeaveStatus.REJECTED)
            and not over,
        }
        return [action for action, is_possible in possible.items() if is_possible]

    def _wait_for_turn(self, request_id: UUID) -> None:
        """Without this, two changes at the same moment could both spend the last day, or both
        decide the same request.

        It writes the requester's own name back, because a write makes the next one wait for our
        commit, in SQLite and in PostgreSQL. It comes first, so what we read after it is current.
        """
        requester = select(LeaveRequest.requester_id).where(LeaveRequest.id == request_id)
        self._session.execute(
            update(Employee)
            .where(Employee.id == requester.scalar_subquery())
            .values(name=Employee.name)
            .execution_options(synchronize_session=False)
        )

    def _authorized_request(self, action: Action, request_id: UUID) -> LeaveRequest:
        request = self._session.get(LeaveRequest, request_id)
        # Asked even when nothing has this ID, so a wrong guess looks the same and is audited too.
        record = _record(request) if request else Record("leave_request", id=request_id)
        authorize(self._session, self._actor, action, record)
        if request is None:
            raise not_found()
        return request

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

    def _tell(self, person: Employee | None, text: str) -> None:
        """Saved together with the change it is about. Nobody hears about their own action."""
        if person and person.id != self._actor.employee_id:
            notifications.add(self._session, person.id, text)

    def _tell_approver_of_new(self, request: LeaveRequest) -> None:
        dates = day_range(request.start_date, request.end_date)
        text = f"{request.requester.name} asks for {request.leave_type} leave, {dates}."
        if old := request.replaces:
            old_dates = day_range(old.start_date, old.end_date)
            text = (
                f"{request.requester.name} asks for other dates for {request.leave_type} leave: "
                f"{dates} instead of {old_dates}."
            )
        self._tell(request.approver, text)


def _record(request: LeaveRequest) -> Record:
    return Record(
        "leave_request",
        id=request.id,
        owner_id=request.requester_id,
        manager_id=request.requester.manager_id,
        approver_id=request.approver_id,
    )


def with_people() -> Select[tuple[LeaveRequest]]:
    return select(LeaveRequest).options(
        joinedload(LeaveRequest.requester),
        joinedload(LeaveRequest.approver),
        joinedload(LeaveRequest.decided_by),
        joinedload(LeaveRequest.replaces),
    )
