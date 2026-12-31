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


class AccountService:
    """Everything here is done as `actor`, who must be a system administrator."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def can_change(self, account: Account) -> bool:
        return decide(self._actor, Action.ACCOUNT_MANAGE, _record(account)) is Decision.ALLOWED

    def list_accounts(self) -> Sequence[Account]:
        self._authorize()
        return self._session.scalars(
            select(Account)
            .join(Account.employee)
            .options(joinedload(Account.employee))
            .order_by(Employee.name)
        ).all()

    def list_candidates(self) -> Sequence[Employee]:
        """Employees who don't have an account yet."""
        self._authorize()
        has_account = select(Account.employee_id)
        return self._session.scalars(
            select(Employee).where(Employee.id.not_in(has_account)).order_by(Employee.name)
        ).all()

    def create(self, employee_id: UUID, email: str, role: Role) -> tuple[Account, str]:
        """Returns the account and its temporary password, which is never stored or shown again."""
        self._authorize()
        email = normal_email(email)
        if self._session.get(Employee, employee_id) is None:
            raise not_found()
        if self._session.scalar(select(Account.id).where(Account.employee_id == employee_id)):
            raise AppError(409, "account_exists", "This person already has an account.")
        if self._session.scalar(select(Account.id).where(Account.email == email)):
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
        self._session.add(account)
        self._session.flush()
        self._audit(account, "account.create", f"as {role}")
        self._session.commit()
        return account, password

    def change(self, account_id: UUID, role: Role | None, active: bool | None) -> Account:
        account = self._find(account_id)
        if role is not None and role is not account.role:
            self._audit(account, "account.change_role", f"{account.role} to {role}")
            account.role = role
        if active is not None and active is not account.active:
            self._audit(account, "account.turn_on" if active else "account.turn_off")
            account.active = active
            if not active:
                end_sessions(self._session, account)
        self._session.commit()
        return account

    def reset_password(self, account_id: UUID) -> tuple[Account, str]:
        account = self._find(account_id)
        password = passwords.new_temporary_password()
        account.password_hash = passwords.hash_password(password)
        account.must_change_password = True
        end_sessions(self._session, account)
        self._audit(account, "account.reset_password")
        self._session.commit()
        return account, password

    def _authorize(self, record: Record | None = None) -> None:
        authorize(self._session, self._actor, Action.ACCOUNT_MANAGE, record)

    def _find(self, account_id: UUID) -> Account:
        self._authorize()
        account = self._session.get(Account, account_id)
        if account is None:
            raise not_found()
        self._authorize(_record(account))
        return account

    def _audit(self, account: Account, action: str, reason: str | None = None) -> None:
        audit.add(
            self._session,
            action,
            AuditResult.ALLOWED,
            actor_id=self._actor.employee_id,
            record_type="account",
            record_id=account.id,
            reason=reason,
        )
