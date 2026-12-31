from uuid import UUID

from fastapi import APIRouter
from pydantic import Field

from app.models import Account, Role
from app.routes.dependencies import CurrentActor, Database, Input, Output
from app.services import accounts
from app.services.permissions import Actor

router = APIRouter(prefix="/api/accounts", tags=["Accounts"])


class NewAccount(Input):
    employee_id: UUID
    email: str = Field(max_length=254, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")
    role: Role


class AccountChange(Input):
    role: Role | None = None
    active: bool | None = None


class AccountOut(Output):
    id: UUID
    employee_id: UUID
    name: str
    job_title: str
    email: str
    role: Role
    active: bool
    must_change_password: bool
    can_change: bool


class AccountWithPassword(Output):
    account: AccountOut
    temporary_password: str


class Candidate(Output):
    id: UUID
    name: str
    job_title: str


class AccountList(Output):
    items: list[AccountOut]
    next_cursor: str | None = None


class CandidateList(Output):
    items: list[Candidate]
    next_cursor: str | None = None


def _out(actor: Actor, account: Account) -> AccountOut:
    return AccountOut(
        id=account.id,
        employee_id=account.employee_id,
        name=account.employee.name,
        job_title=account.employee.job_title,
        email=account.email,
        role=account.role,
        active=account.active,
        must_change_password=account.must_change_password,
        can_change=accounts.can_change(actor, account),
    )


@router.get("")
def get_accounts(actor: CurrentActor, session: Database) -> AccountList:
    return AccountList(items=[_out(actor, a) for a in accounts.list_accounts(session, actor)])


@router.get("/candidates")
def get_candidates(actor: CurrentActor, session: Database) -> CandidateList:
    people = accounts.list_candidates(session, actor)
    return CandidateList(items=[Candidate.model_validate(person) for person in people])


@router.post("", status_code=201)
def post_account(new: NewAccount, actor: CurrentActor, session: Database) -> AccountWithPassword:
    account, password = accounts.create(session, actor, new.employee_id, new.email, new.role)
    return AccountWithPassword(account=_out(actor, account), temporary_password=password)


@router.patch("/{account_id}")
def patch_account(
    account_id: UUID, change: AccountChange, actor: CurrentActor, session: Database
) -> AccountOut:
    account = accounts.change(session, actor, account_id, change.role, change.active)
    return _out(actor, account)


@router.post("/{account_id}/reset-password")
def post_reset_password(
    account_id: UUID, actor: CurrentActor, session: Database
) -> AccountWithPassword:
    account, password = accounts.reset_password(session, actor, account_id)
    return AccountWithPassword(account=_out(actor, account), temporary_password=password)
