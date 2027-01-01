"""The one permission function. The table below is a copy of the role matrix in docs/RULES.md,
and a test fails when the two differ."""

from dataclasses import dataclass
from enum import Enum, StrEnum
from uuid import UUID

from sqlalchemy.orm import Session

from app.errors import forbidden, not_found
from app.models import AuditResult, Readers, Role
from app.services import audit


class Action(StrEnum):
    PROFILE_READ = "profile.read"
    PROFILE_READ_CONTACT = "profile.read_contact"
    PROFILE_UPDATE_CONTACT = "profile.update_contact"
    LEAVE_BALANCE_READ = "leave_balance.read"
    LEAVE_REQUEST_READ = "leave_request.read"
    LEAVE_REQUEST_CREATE = "leave_request.create"
    LEAVE_REQUEST_WITHDRAW = "leave_request.withdraw"
    LEAVE_REQUEST_CHANGE_DATES = "leave_request.change_dates"
    LEAVE_REQUEST_DECIDE = "leave_request.decide"
    LEAVE_REQUEST_ASSIGN_APPROVER = "leave_request.assign_approver"
    LEAVE_REQUEST_OVERRIDE = "leave_request.override"
    NOTIFICATION_READ = "notification.read"
    PAYROLL_READ = "payroll.read"
    TICKET_CREATE = "ticket.create"
    TICKET_READ = "ticket.read"
    TICKET_UPDATE = "ticket.update"
    POLICY_READ = "policy.read"
    POLICY_MANAGE = "policy.manage"
    POLICY_CHANGE_READERS = "policy.change_readers"
    CHAT_USE = "chat.use"
    CHAT_DELETE = "chat.delete"
    ACCOUNT_MANAGE = "account.manage"
    AUDIT_READ = "audit.read"


class Scope(StrEnum):
    OWN = "Own"
    TEAM = "Team"
    ASSIGNED = "Assigned"
    ALL = "All"
    NOT_OWN = "Not own"
    FOR_EVERYONE = "For everyone"
    FOR_MANAGERS = "For managers"
    HR_EVENTS = "HR events"
    ACCOUNT_EVENTS = "Account events"


Scopes = frozenset[Scope]
NO: Scopes = frozenset()
OWN = frozenset({Scope.OWN})
ALL = frozenset({Scope.ALL})
ALL_EXCEPT_OWN = frozenset({Scope.ALL, Scope.NOT_OWN})
OWN_AND_TEAM = frozenset({Scope.OWN, Scope.TEAM})
ASSIGNED_NEVER_OWN = frozenset({Scope.ASSIGNED, Scope.NOT_OWN})
FOR_EVERYONE = frozenset({Scope.FOR_EVERYONE})


def _row(employee: Scopes, manager: Scopes, hr: Scopes, system: Scopes) -> dict[Role, Scopes]:
    return {
        Role.EMPLOYEE: employee,
        Role.MANAGER: manager,
        Role.HR_ADMIN: hr,
        Role.SYSTEM_ADMIN: system,
    }


EVERYONES_OWN = _row(OWN, OWN, OWN, OWN)

MATRIX: dict[Action, dict[Role, Scopes]] = {
    Action.PROFILE_READ: _row(OWN, OWN_AND_TEAM, ALL, OWN),
    Action.PROFILE_READ_CONTACT: _row(OWN, OWN, ALL, OWN),
    Action.PROFILE_UPDATE_CONTACT: EVERYONES_OWN,
    Action.LEAVE_BALANCE_READ: _row(OWN, OWN_AND_TEAM, ALL, OWN),
    Action.LEAVE_REQUEST_READ: _row(OWN, OWN_AND_TEAM | {Scope.ASSIGNED}, ALL, OWN),
    Action.LEAVE_REQUEST_CREATE: EVERYONES_OWN,
    Action.LEAVE_REQUEST_WITHDRAW: EVERYONES_OWN,
    Action.LEAVE_REQUEST_CHANGE_DATES: EVERYONES_OWN,
    Action.LEAVE_REQUEST_DECIDE: _row(NO, ASSIGNED_NEVER_OWN, ASSIGNED_NEVER_OWN, NO),
    Action.LEAVE_REQUEST_ASSIGN_APPROVER: _row(NO, NO, ALL_EXCEPT_OWN, NO),
    Action.LEAVE_REQUEST_OVERRIDE: _row(NO, NO, ALL_EXCEPT_OWN, NO),
    Action.NOTIFICATION_READ: EVERYONES_OWN,
    Action.PAYROLL_READ: EVERYONES_OWN,
    Action.TICKET_CREATE: EVERYONES_OWN,
    Action.TICKET_READ: _row(OWN, OWN, ALL, OWN),
    Action.TICKET_UPDATE: _row(NO, NO, ALL, NO),
    Action.POLICY_READ: _row(FOR_EVERYONE, FOR_EVERYONE | {Scope.FOR_MANAGERS}, ALL, FOR_EVERYONE),
    Action.POLICY_MANAGE: _row(NO, NO, ALL, NO),
    Action.POLICY_CHANGE_READERS: _row(NO, NO, ALL, ALL),
    Action.CHAT_USE: EVERYONES_OWN,
    Action.CHAT_DELETE: EVERYONES_OWN,
    Action.ACCOUNT_MANAGE: _row(NO, NO, NO, ALL_EXCEPT_OWN),
    Action.AUDIT_READ: _row(
        NO, NO, frozenset({Scope.HR_EVENTS}), frozenset({Scope.ACCOUNT_EVENTS})
    ),
}


@dataclass(frozen=True)
class Actor:
    """The signed-in person. Built from the session and nothing else."""

    account_id: UUID
    employee_id: UUID
    name: str
    email: str
    role: Role
    must_change_password: bool = False


@dataclass(frozen=True)
class Record:
    """What the rules need to know about the thing someone wants to touch."""

    kind: str
    id: UUID | None = None
    owner_id: UUID | None = None
    manager_id: UUID | None = None
    approver_id: UUID | None = None
    readers: Readers | None = None


class Decision(Enum):
    ALLOWED = "allowed"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"


def decide(actor: Actor, action: Action, record: Record | None = None) -> Decision:
    """Without a record, this only answers whether the role may ever do the action."""
    scopes = MATRIX[action][actor.role]
    if not scopes:
        return Decision.FORBIDDEN
    if record is None:
        return Decision.ALLOWED

    me = actor.employee_id
    if Scope.NOT_OWN in scopes and record.owner_id == me:
        return Decision.FORBIDDEN

    covered = {
        Scope.ALL: True,
        Scope.OWN: record.owner_id == me,
        Scope.TEAM: record.manager_id == me,
        Scope.ASSIGNED: record.approver_id == me,
        Scope.FOR_EVERYONE: record.readers is Readers.EVERYONE,
        Scope.FOR_MANAGERS: record.readers is Readers.MANAGERS,
    }
    if any(covered.get(scope, False) for scope in scopes):
        return Decision.ALLOWED
    return Decision.NOT_FOUND


def authorize(session: Session, actor: Actor, action: Action, record: Record | None = None) -> None:
    """Stop the request unless the rules allow it. A refusal is saved in the audit history.

    Call this before changing anything: a refusal throws away unsaved work.
    """
    decision = decide(actor, action, record)
    if decision is Decision.ALLOWED:
        return

    session.rollback()
    audit.add(
        session,
        action,
        AuditResult.DENIED,
        actor_id=actor.employee_id,
        record_type=record.kind if record else action.split(".")[0],
        record_id=record.id if record else None,
        reason=decision.value,
    )
    session.commit()
    raise forbidden() if decision is Decision.FORBIDDEN else not_found()


def allowed_actions(role: Role) -> list[Action]:
    return [action for action, roles in MATRIX.items() if roles[role]]
