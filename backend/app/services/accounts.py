from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.errors import AppError, not_found
from app.models import Account, AuditResult, Employee, Role
from app.services import audit, passwords
from app.services.permissions import Action, Actor, Decision, Record, authorize, decide
from app.services.sign_in import end_sessions, normal_email


def _record(account: Account) -> Record:
    return Record("account", id=account.id, owner_id=account.employee_id)


def _find(session: Session, actor: Actor, account_id: UUID) -> Account:
    authorize(session, actor, Action.ACCOUNT_MANAGE)
    account = session.get(Account, account_id)
    if account is None:
        raise not_found()
    authorize(session, actor, Action.ACCOUNT_MANAGE, _record(account))
    return account


def _audit(
    session: Session, actor: Actor, account: Account, action: str, reason: str | None = None
) -> None:
    audit.add(
        session,
        action,
        AuditResult.ALLOWED,
        actor_id=actor.employee_id,
        record_type="account",
        record_id=account.id,
        reason=reason,
    )


def can_change(actor: Actor, account: Account) -> bool:
    return decide(actor, Action.ACCOUNT_MANAGE, _record(account)) is Decision.ALLOWED


def list_accounts(session: Session, actor: Actor) -> Sequence[Account]:
    authorize(session, actor, Action.ACCOUNT_MANAGE)
    return session.scalars(
        select(Account)
        .join(Account.employee)
        .options(joinedload(Account.employee))
        .order_by(Employee.name)
    ).all()


def list_candidates(session: Session, actor: Actor) -> Sequence[Employee]:
    """Employees who don't have an account yet."""
    authorize(session, actor, Action.ACCOUNT_MANAGE)
    has_account = select(Account.employee_id)
    return session.scalars(
        select(Employee).where(Employee.id.not_in(has_account)).order_by(Employee.name)
    ).all()


def create(
    session: Session, actor: Actor, employee_id: UUID, email: str, role: Role
) -> tuple[Account, str]:
    """Returns the account and its temporary password, which is never stored or shown again."""
    authorize(session, actor, Action.ACCOUNT_MANAGE)
    email = normal_email(email)
    if session.get(Employee, employee_id) is None:
        raise not_found()
    if session.scalar(select(Account.id).where(Account.employee_id == employee_id)):
        raise AppError(409, "account_exists", "This person already has an account.")
    if session.scalar(select(Account.id).where(Account.email == email)):
        raise AppError(
            409,
            "email_taken",
            "Another account uses this email.",
            {"email": "Another account uses this email."},
        )

    password = passwords.new_temporary_password()
    account = Account(
        employee_id=employee_id,
        email=email,
        role=role,
        password_hash=passwords.hash_password(password),
    )
    session.add(account)
    session.flush()
    _audit(session, actor, account, "account.create", f"as {role}")
    session.commit()
    return account, password


def change(
    session: Session, actor: Actor, account_id: UUID, role: Role | None, active: bool | None
) -> Account:
    account = _find(session, actor, account_id)
    if role is not None and role is not account.role:
        _audit(session, actor, account, "account.change_role", f"{account.role} to {role}")
        account.role = role
    if active is not None and active is not account.active:
        _audit(session, actor, account, "account.turn_on" if active else "account.turn_off")
        account.active = active
        if not active:
            end_sessions(session, account)
    session.commit()
    return account


def reset_password(session: Session, actor: Actor, account_id: UUID) -> tuple[Account, str]:
    account = _find(session, actor, account_id)
    password = passwords.new_temporary_password()
    account.password_hash = passwords.hash_password(password)
    account.must_change_password = True
    end_sessions(session, account)
    _audit(session, actor, account, "account.reset_password")
    session.commit()
    return account, password
