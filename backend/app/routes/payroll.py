from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.routes.dependencies import CurrentActor, Database, Output
from app.services.payroll import PayrollService

router = APIRouter(prefix="/api", tags=["Payroll"])

Period = Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]


class PayrollOut(Output):
    period: str
    gross_cents: int
    deductions_cents: int
    net_cents: int
    currency: str
    pay_date: date
    bank_account_last4: str


def payroll_service(session: Database, actor: CurrentActor) -> PayrollService:
    return PayrollService(session, actor)


# Reading your own is the only route. Another person's payroll has no address at all.
@router.get("/me/payroll")
def get_my_payroll(
    payroll: Annotated[PayrollService, Depends(payroll_service)], period: Period = None
) -> PayrollOut:
    return PayrollOut.model_validate(payroll.get_own_summary(period))
