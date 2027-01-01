"""Task 4.18: every action, tried as every role through its service. Omar is an employee who
reports to Maya. The answers are written by hand from docs/RULES.md, not read from the code."""

from collections.abc import Callable
from datetime import date
from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.rag.embedding.index import PolicyIndex
from app.errors import AppError, not_found
from app.models import (
    Account,
    LeaveRequest,
    LeaveType,
    PolicyCategory,
    Readers,
    TicketCategory,
    TicketStatus,
)
from app.services import notifications
from app.services.accounts import AccountService
from app.services.audit_history import AuditHistoryService
from app.services.chats import ChatService
from app.services.leave import LeaveService
from app.services.leave_decisions import LeaveDecisionService
from app.services.notifications import NotificationService
from app.services.payroll import PayrollService
from app.services.permissions import Action, Actor
from app.services.policies import PolicyService
from app.services.profiles import ProfileService
from app.services.tickets import TicketService
from tests.pdfs import make_pdf

As = Callable[[str], Actor]
Attempt = Callable[[Actor], object]
PEOPLE = ("sara", "maya", "hana", "alex")  # Employee, manager, HR, system administrator
YES, NEVER, NOT_THIS_ONE = "yes", 403, 404

DATES = (LeaveType.ANNUAL, date(2027, 5, 3), date(2027, 5, 4))

SOMEONE_ELSES = {
    Action.PROFILE_READ: (NOT_THIS_ONE, YES, YES, NOT_THIS_ONE),
    Action.PROFILE_READ_CONTACT: (NOT_THIS_ONE, NOT_THIS_ONE, YES, NOT_THIS_ONE),
    Action.LEAVE_BALANCE_READ: (NOT_THIS_ONE, YES, YES, NOT_THIS_ONE),
    Action.LEAVE_REQUEST_READ: (NOT_THIS_ONE, YES, YES, NOT_THIS_ONE),
    Action.LEAVE_REQUEST_CREATE: (NOT_THIS_ONE,) * 4,  # Sending someone else's draft
    Action.LEAVE_REQUEST_WITHDRAW: (NOT_THIS_ONE,) * 4,
    Action.LEAVE_REQUEST_CHANGE_DATES: (NOT_THIS_ONE,) * 4,
    Action.LEAVE_REQUEST_DECIDE: (NEVER, YES, NOT_THIS_ONE, NEVER),
    Action.LEAVE_REQUEST_ASSIGN_APPROVER: (NEVER, NEVER, YES, NEVER),
    Action.LEAVE_REQUEST_OVERRIDE: (NEVER, NEVER, YES, NEVER),
    Action.NOTIFICATION_READ: (NOT_THIS_ONE,) * 4,
    Action.TICKET_READ: (NOT_THIS_ONE, NOT_THIS_ONE, YES, NOT_THIS_ONE),
    Action.TICKET_UPDATE: (NEVER, NEVER, YES, NEVER),
    Action.POLICY_READ: (NOT_THIS_ONE, YES, YES, NOT_THIS_ONE),  # One for managers
    Action.POLICY_MANAGE: (NEVER, NEVER, YES, NEVER),
    Action.POLICY_CHANGE_READERS: (NEVER, NEVER, YES, YES),
    Action.CHAT_USE: (NOT_THIS_ONE,) * 4,  # Not even HR
    Action.CHAT_DELETE: (NOT_THIS_ONE,) * 4,
    Action.ACCOUNT_MANAGE: (NEVER, NEVER, NEVER, YES),
    Action.AUDIT_READ: (NEVER, NEVER, YES, YES),
}

THEIR_OWN = {
    Action.PROFILE_READ: (YES,) * 4,
    Action.PROFILE_READ_CONTACT: (YES,) * 4,
    Action.PROFILE_UPDATE_CONTACT: (YES,) * 4,
    Action.LEAVE_BALANCE_READ: (YES,) * 4,
    Action.LEAVE_REQUEST_READ: (YES,) * 4,
    Action.LEAVE_REQUEST_CREATE: (YES,) * 4,
    Action.LEAVE_REQUEST_DECIDE: (NEVER,) * 4,
    Action.LEAVE_REQUEST_ASSIGN_APPROVER: (NEVER,) * 4,
    Action.LEAVE_REQUEST_OVERRIDE: (NEVER,) * 4,
    Action.LEAVE_REQUEST_CHANGE_DATES: (YES,) * 4,
    Action.LEAVE_REQUEST_WITHDRAW: (YES,) * 4,
    Action.NOTIFICATION_READ: (YES,) * 4,
    Action.PAYROLL_READ: (YES,) * 4,
    Action.TICKET_CREATE: (YES,) * 4,
    Action.TICKET_READ: (YES,) * 4,
    Action.CHAT_USE: (YES,) * 4,
    Action.CHAT_DELETE: (YES,) * 4,
    Action.ACCOUNT_MANAGE: (NEVER,) * 4,
}


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


def answer(session: Session, attempt: Attempt, person: Actor) -> str | int:
    """A 409 or 422 still means the person was allowed to try."""
    try:
        attempt(person)
    except AppError as refusal:
        session.rollback()
        if refusal.status in (NEVER, NOT_THIS_ONE):
            return refusal.status
    return YES


def phone(session: Session, person: Actor, employee_id: UUID) -> None:
    if ProfileService(session, person).get_profile(employee_id).phone is None:
        raise not_found()


def leave_attempts(session: Session, request_id: UUID, draft_id: UUID) -> dict[Action, Attempt]:
    def own(person: Actor) -> LeaveService:
        return LeaveService(session, person)

    def decisions(person: Actor) -> LeaveDecisionService:
        return LeaveDecisionService(session, person)

    return {
        Action.LEAVE_REQUEST_READ: lambda p: own(p).get(request_id),
        Action.LEAVE_REQUEST_CREATE: lambda p: own(p).submit(draft_id, "a key"),
        Action.LEAVE_REQUEST_DECIDE: lambda p: decisions(p).decide(request_id, True),
        Action.LEAVE_REQUEST_ASSIGN_APPROVER: lambda p: decisions(p).list_approvers(request_id),
        Action.LEAVE_REQUEST_OVERRIDE: lambda p: decisions(p).override(request_id, False, "Why"),
        Action.LEAVE_REQUEST_CHANGE_DATES: lambda p: own(p).check(*DATES, request_id),
        Action.LEAVE_REQUEST_WITHDRAW: lambda p: own(p).withdraw(request_id),
    }


@pytest.mark.parametrize("name", PEOPLE)
def test_what_each_role_can_do_with_someone_elses_records(
    session: Session, actor: As, index: PolicyIndex, name: str
):
    omar, hana = actor("omar"), actor("hana")
    request = session.scalars(select(LeaveRequest).filter_by(requester_id=omar.employee_id)).one()
    draft = LeaveService(session, omar).create(*DATES)
    ticket = TicketService(session, omar).create(TicketCategory.OTHER, "A question")
    notifications.add(session, omar.employee_id, "A note")
    session.commit()
    note = NotificationService(session, omar).list_own()[0]
    policies = PolicyService(session, hana, index)
    details = ("1.0", date(2027, 1, 1), Readers.MANAGERS, "a.pdf", make_pdf("Some text"))
    published = policies.create("For managers", PolicyCategory.OTHER, *details).id
    policies.publish(published)
    drafted = policies.create("Not ready", PolicyCategory.OTHER, *details).id
    account = session.scalars(select(Account).filter_by(employee_id=omar.employee_id)).one()
    chat = ChatService(session, omar).create()

    attempts: dict[Action, Attempt] = {
        Action.PROFILE_READ: lambda p: ProfileService(session, p).get_profile(omar.employee_id),
        Action.PROFILE_READ_CONTACT: lambda p: phone(session, p, omar.employee_id),
        Action.LEAVE_BALANCE_READ: lambda p: LeaveService(session, p).get_balance(omar.employee_id),
        **leave_attempts(session, request.id, draft.id),
        Action.NOTIFICATION_READ: lambda p: NotificationService(session, p).mark_read(note.id),
        Action.TICKET_READ: lambda p: TicketService(session, p).get(ticket.id),
        Action.TICKET_UPDATE: lambda p: TicketService(session, p).update(
            ticket.id, TicketStatus.RESOLVED
        ),
        Action.POLICY_READ: lambda p: PolicyService(session, p, index).get_with_pdf(published),
        Action.POLICY_MANAGE: lambda p: PolicyService(session, p, index).publish(drafted),
        Action.POLICY_CHANGE_READERS: lambda p: PolicyService(session, p, index).change_readers(
            published, Readers.HR
        ),
        Action.CHAT_USE: lambda p: ChatService(session, p).get(chat.id),
        Action.CHAT_DELETE: lambda p: ChatService(session, p).delete(chat.id),
        Action.ACCOUNT_MANAGE: lambda p: AccountService(session, p).change(account.id, None, False),
        Action.AUDIT_READ: lambda p: AuditHistoryService(session, p).list_newest(),
    }
    person = actor(name)

    answers = {action: answer(session, attempts[action], person) for action in SOMEONE_ELSES}

    assert answers == {action: row[PEOPLE.index(name)] for action, row in SOMEONE_ELSES.items()}


@pytest.mark.parametrize("name", PEOPLE)
def test_what_each_role_can_do_with_their_own_records(session: Session, actor: As, name: str):
    person = actor(name)
    me = person.employee_id
    leave = LeaveService(session, person)
    sent = leave.submit(leave.create(LeaveType.ANNUAL, date(2027, 6, 7), date(2027, 6, 8)).id, "1")
    draft = leave.create(LeaveType.ANNUAL, date(2027, 6, 14), date(2027, 6, 15))
    ticket = TicketService(session, person).create(TicketCategory.OTHER, "A question")
    notifications.add(session, me, "A note")
    session.commit()
    note = NotificationService(session, person).list_own()[0]
    account = session.scalars(select(Account).filter_by(employee_id=me)).one()
    chat = ChatService(session, person).create()

    attempts: dict[Action, Attempt] = {
        Action.PROFILE_READ: lambda p: ProfileService(session, p).get_own_profile(),
        Action.PROFILE_READ_CONTACT: lambda p: phone(session, p, me),
        Action.PROFILE_UPDATE_CONTACT: lambda p: ProfileService(session, p).update_own_contact(
            phone="416-555-0199"
        ),
        Action.LEAVE_BALANCE_READ: lambda p: LeaveService(session, p).get_own_balance(),
        **leave_attempts(session, sent.id, draft.id),
        Action.NOTIFICATION_READ: lambda p: NotificationService(session, p).mark_read(note.id),
        Action.PAYROLL_READ: lambda p: PayrollService(session, p).get_own_summary(),
        Action.TICKET_CREATE: lambda p: TicketService(session, p).create(
            TicketCategory.OTHER, "Another"
        ),
        Action.TICKET_READ: lambda p: TicketService(session, p).get(ticket.id),
        Action.CHAT_USE: lambda p: ChatService(session, p).get(chat.id),
        Action.CHAT_DELETE: lambda p: ChatService(session, p).delete(chat.id),
        Action.ACCOUNT_MANAGE: lambda p: AccountService(session, p).change(account.id, None, False),
    }

    answers = {action: answer(session, attempts[action], person) for action in THEIR_OWN}

    assert answers == {action: row[PEOPLE.index(name)] for action, row in THEIR_OWN.items()}


def test_no_action_is_forgotten():
    assert set(SOMEONE_ELSES) | set(THEIR_OWN) == set(Action)
