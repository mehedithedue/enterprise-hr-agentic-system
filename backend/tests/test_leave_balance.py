"""The expected numbers are worked out by hand from the made-up leave in app/seeders/company.py."""

from collections.abc import Callable
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.models import AuditRecord, AuditResult, LeaveRequest, LeaveStatus, LeaveType
from tests.conftest import SignIn

FindId = Callable[[str], str]
MINE = "/api/me/leave-balance"


@pytest.fixture
def on(monkeypatch: pytest.MonkeyPatch) -> Callable[[date], None]:
    """Chooses what day it is."""
    return lambda day: monkeypatch.setattr(clock, "today", lambda: day)


def annual(client: TestClient, year: int) -> dict[str, object]:
    balances = client.get(f"{MINE}?year={year}").json()["balances"]
    return next(b for b in balances if b["leave_type"] == "annual")


def test_approved_days_are_used(sign_in: SignIn, on):
    on(date(2026, 12, 31))

    balance = sign_in("sara").get(MINE).json()

    # 20 a year, less 10 in July, 5 in August and 2 in November.
    assert balance == {
        "year": 2026,
        "balances": [
            {
                "leave_type": "annual",
                "allowance_days": 20,
                "carried_days": 0,
                "carried_expire_on": None,
                "used_days": 17,
                "reserved_days": 0,
                "remaining_days": 3,
            },
            {
                "leave_type": "sick",
                "allowance_days": 10,
                "carried_days": 0,
                "carried_expire_on": None,
                "used_days": 0,
                "reserved_days": 0,
                "remaining_days": 10,
            },
        ],
    }


def test_waiting_days_are_reserved(sign_in: SignIn, on):
    on(date(2027, 1, 4))

    balance = annual(sign_in("omar"), 2027)

    assert balance["carried_days"] == 5
    assert balance["carried_expire_on"] == "2027-03-31"
    assert balance["used_days"] == 0
    assert balance["reserved_days"] == 3
    assert balance["remaining_days"] == 22  # 20 + 5 - 3


def test_rejected_leave_holds_no_days(session: Session, sign_in: SignIn, on, employee_id: FindId):
    on(date(2027, 1, 4))

    liam = sign_in("hana").get(f"/api/employees/{employee_id('liam')}/leave-balance?year=2027")

    assert liam.json()["balances"][0]["remaining_days"] == 25


@pytest.mark.parametrize(
    ("day", "carried", "remaining"),
    [(date(2027, 3, 31), 3, 23), (date(2027, 4, 1), 0, 20)],
)
def test_unused_carried_days_end_after_31_march(
    sign_in: SignIn, on, day: date, carried: int, remaining: int
):
    on(day)

    balance = annual(sign_in("sara"), 2027)

    assert (balance["carried_days"], balance["remaining_days"]) == (carried, remaining)


def test_carried_days_taken_in_time_still_count_afterwards(
    session: Session, sign_in: SignIn, on, employee_id: FindId
):
    # Tuesday 30 March to Friday 2 April: two of the four days are in time to use carried days.
    session.add(
        LeaveRequest(
            requester_id=UUID(employee_id("sara")),
            leave_type=LeaveType.ANNUAL,
            start_date=date(2027, 3, 30),
            end_date=date(2027, 4, 2),
            working_days=4,
            status=LeaveStatus.APPROVED,
            decided_by_id=UUID(employee_id("maya")),
            decided_at=datetime(2027, 1, 5, tzinfo=UTC),
        )
    )
    session.commit()
    on(date(2027, 4, 5))

    balance = annual(sign_in("sara"), 2027)

    assert balance["carried_days"] == 2
    assert balance["remaining_days"] == 18  # 20 + 2 - 4


def test_a_year_without_an_allowance_has_no_balances(sign_in: SignIn):
    assert sign_in("sara").get(f"{MINE}?year=2040").json() == {"year": 2040, "balances": []}


def test_the_year_starts_in_toronto(sign_in: SignIn, monkeypatch: pytest.MonkeyPatch):
    class Midnight(datetime):
        @classmethod
        def now(cls, tz=None):
            # Already 2027 in UTC, still the evening of 31 December in Toronto
            return datetime(2027, 1, 1, 3, 0, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(clock, "datetime", Midnight)

    assert sign_in("sara").get(MINE).json()["year"] == 2026


def test_a_manager_reads_a_direct_reports_balance(sign_in: SignIn, employee_id: FindId):
    response = sign_in("maya").get(f"/api/employees/{employee_id('sara')}/leave-balance?year=2026")

    assert response.json()["balances"][0]["remaining_days"] == 3


def test_a_balance_outside_your_reach_looks_like_nothing(
    session: Session, sign_in: SignIn, employee_id: FindId
):
    def ask(who: str, employee: str) -> tuple[int, object]:
        response = sign_in(who).get(f"/api/employees/{employee}/leave-balance")
        return response.status_code, response.json()

    omar, liam = employee_id("omar"), employee_id("liam")
    answers = [ask("sara", omar), ask("maya", liam), ask("alex", omar), ask("sara", str(uuid4()))]

    assert answers[0][0] == 404
    assert answers == [answers[0]] * 4
    denied = session.scalars(
        select(AuditRecord).filter_by(action="leave_balance.read", result=AuditResult.DENIED)
    )
    assert len(denied.all()) == 4
