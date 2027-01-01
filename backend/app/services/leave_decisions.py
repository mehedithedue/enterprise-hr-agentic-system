from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from app.errors import AppError, invalid
from app.models import Employee, LeaveRequest, LeaveStatus
from app.services.leave_requests import LeaveRequests, with_people
from app.services.leave_rules import (
    can_move,
    day_range,
    move,
    moved_on,
    replaced_leave,
    stop_if_started,
)
from app.services.permissions import Action, authorize


class LeaveDecisionService(LeaveRequests):
    """Decisions that only a person makes, on their own screen. The assistant never gets this
    class. See docs/adr/0002-managers-decide-outside-the-chat.md."""

    def list_assigned(self) -> Sequence[LeaveRequest]:
        """What is waiting for the actor's decision, soonest leave first."""
        authorize(self._session, self._actor, Action.LEAVE_REQUEST_DECIDE)
        return self._session.scalars(
            with_people()
            .where(
                LeaveRequest.approver_id == self._actor.employee_id,
                LeaveRequest.status == LeaveStatus.PENDING_APPROVAL,
            )
            .order_by(LeaveRequest.start_date)
        ).all()

    def decide(self, request_id: UUID, approve: bool, comment: str | None = None) -> LeaveRequest:
        """Records the approver's answer. It is final for them: only HR can change it."""
        self._wait_for_turn(request_id)
        request = self._authorized_request(Action.LEAVE_REQUEST_DECIDE, request_id)
        if request.status is not LeaveStatus.PENDING_APPROVAL:
            raise moved_on()
        self._record_decision(request, approve, (comment or "").strip() or None)
        self._audit(request, Action.LEAVE_REQUEST_DECIDE, reason=request.status)
        self._session.commit()
        return request

    def override(self, request_id: UUID, approve: bool, reason: str) -> LeaveRequest:
        """Decides in the approver's place, or changes a decision, always with a reason."""
        self._wait_for_turn(request_id)
        request = self._authorized_request(Action.LEAVE_REQUEST_OVERRIDE, request_id)
        reason = reason.strip()
        if not reason:
            message = "Say why you decide this in place of the approver."
            raise AppError(422, "reason_required", message, {"reason": message})
        before = request.status
        if not can_move(request, LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED):
            raise moved_on()
        if before is not LeaveStatus.PENDING_APPROVAL:
            stop_if_started(request, "so the decision stays")
        if approve and before is LeaveStatus.REJECTED:
            # A rejected request held no days, so other leave may have taken them.
            self._rules.check(
                request.requester,
                request.leave_type,
                request.start_date,
                request.end_date,
                replaces=replaced_leave(request),
                name=request.requester.name,
            ).require()
        self._record_decision(request, approve, reason, is_override=True)
        self._audit(
            request, Action.LEAVE_REQUEST_OVERRIDE, reason=f"{before} to {request.status}: {reason}"
        )
        dates = day_range(request.start_date, request.end_date)
        text = (
            f"{self._actor.name} from HR {request.status} {request.requester.name}'s "
            f"{request.leave_type} leave, {dates}."
        )
        self._tell(request.approver, text)
        self._session.commit()
        return request

    def list_approvers(self, request_id: UUID) -> list[Employee]:
        """The people HR can choose from for this request."""
        request = self._authorized_request(Action.LEAVE_REQUEST_ASSIGN_APPROVER, request_id)
        return self._rules.possible_approvers(request.requester)

    def assign_approver(self, request_id: UUID, approver_id: UUID) -> LeaveRequest:
        """Names who decides, when neither the manager nor the backup can."""
        self._wait_for_turn(request_id)
        request = self._authorized_request(Action.LEAVE_REQUEST_ASSIGN_APPROVER, request_id)
        if request.status is not LeaveStatus.SUBMITTED:
            raise moved_on()
        approver = self._session.get(Employee, approver_id)
        if approver is None or not self._rules.can_decide(approver, request.requester):
            raise invalid({"approver_id": "Choose someone who can decide this request."})
        request.approver = approver
        move(request, LeaveStatus.PENDING_APPROVAL)
        self._audit(request, Action.LEAVE_REQUEST_ASSIGN_APPROVER, reason=f"to {approver.name}")
        self._tell_approver_of_new(request)
        self._session.commit()
        return request

    def _record_decision(
        self, request: LeaveRequest, approve: bool, comment: str | None, is_override: bool = False
    ) -> None:
        if approve and request.status is LeaveStatus.PENDING_APPROVAL:
            if self._rules.is_overdrawn(request):
                message = f"{request.requester.name} no longer has enough days for this request."
                raise AppError(422, "insufficient_balance", message)
        if approve and (old := replaced_leave(request)):
            stop_if_started(old, "so these new dates can't be approved")
            move(old, LeaveStatus.WITHDRAWN)
            self._audit(old, Action.LEAVE_REQUEST_WITHDRAW, reason="new dates approved")
        move(request, LeaveStatus.APPROVED if approve else LeaveStatus.REJECTED)
        request.decided_by_id = self._actor.employee_id
        request.decided_at = datetime.now(UTC)
        request.decision_comment = comment
        request.is_override = is_override
        dates = day_range(request.start_date, request.end_date)
        text = f"{self._actor.name} {request.status} your {request.leave_type} leave, {dates}."
        self._tell(request.requester, text)
