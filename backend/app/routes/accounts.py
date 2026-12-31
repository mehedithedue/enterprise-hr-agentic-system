from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field

from app.models import Account, Role
from app.routes.dependencies import CurrentActor, Database, Input, Output
from app.services.accounts import AccountService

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


def account_service(session: Database, actor: CurrentActor) -> AccountService:
    return AccountService(session, actor)


Accounts = Annotated[AccountService, Depends(account_service)]


def _out(accounts: AccountService, account: Account) -> AccountOut:
    return AccountOut(
        id=account.id,
        employee_id=account.employee_id,
        name=account.employee.name,
        job_title=account.employee.job_title,
        email=account.email,
        role=account.role,
        active=account.active,
        must_change_password=account.must_change_password,
        can_change=accounts.can_change(account),
    )


@router.get("")
def get_accounts(accounts: Accounts) -> AccountList:
    return AccountList(items=[_out(accounts, a) for a in accounts.list_accounts()])


@router.get("/candidates")
def get_candidates(accounts: Accounts) -> CandidateList:
    people = accounts.list_candidates()
    return CandidateList(items=[Candidate.model_validate(person) for person in people])


@router.post("", status_code=201)
def post_account(new: NewAccount, accounts: Accounts) -> AccountWithPassword:
    account, password = accounts.create(new.employee_id, new.email, new.role)
    return AccountWithPassword(account=_out(accounts, account), temporary_password=password)


@router.patch("/{account_id}")
def patch_account(account_id: UUID, change: AccountChange, accounts: Accounts) -> AccountOut:
    return _out(accounts, accounts.change(account_id, change.role, change.active))


@router.post("/{account_id}/reset-password")
def post_reset_password(account_id: UUID, accounts: Accounts) -> AccountWithPassword:
    account, password = accounts.reset_password(account_id)
    return AccountWithPassword(account=_out(accounts, account), temporary_password=password)
