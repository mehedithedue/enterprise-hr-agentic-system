from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.models import LeaveType
from app.routes.dependencies import CurrentActor, Database, Output
from app.services.leave import LeaveService

router = APIRouter(prefix="/api", tags=["Leave"])

Year = Annotated[int | None, Query(ge=2000, le=2100)]


class LeaveBalanceOut(Output):
    leave_type: LeaveType
    allowance_days: int
    carried_days: int
    carried_expire_on: date | None
    used_days: int
    reserved_days: int
    remaining_days: int


class YearBalanceOut(Output):
    year: int
    balances: list[LeaveBalanceOut]


def leave_service(session: Database, actor: CurrentActor) -> LeaveService:
    return LeaveService(session, actor)


Leave = Annotated[LeaveService, Depends(leave_service)]


@router.get("/me/leave-balance")
def get_my_leave_balance(leave: Leave, year: Year = None) -> YearBalanceOut:
    return YearBalanceOut.model_validate(leave.get_own_balance(year))


@router.get("/employees/{employee_id}/leave-balance")
def get_employee_leave_balance(
    employee_id: UUID, leave: Leave, year: Year = None
) -> YearBalanceOut:
    return YearBalanceOut.model_validate(leave.get_balance(employee_id, year))
