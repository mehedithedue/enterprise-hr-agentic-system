"""Withdrawing leave and changing its dates. Today is Monday 4 January 2027."""

from datetime import date
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, LeaveAllowance, LeaveRequest
from tests.conftest import SignIn
from tests.test_leave_decisions import decide
from tests.test_leave_requests import REQUESTS, ask, submit


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


@pytest.fixture
def sara(sign_in: SignIn) -> TestClient:
    return sign_in("sara")


@pytest.fixture
def maya(sign_in: SignIn) -> TestClient:
    return sign_in("maya")


@pytest.fixture
def waiting(sara: TestClient) -> str:
    """Sara's request for 3 days, waiting for Maya."""
    return ask(sara, "2027-02-01", "2027-02-03")["id"]


@pytest.fixture
def approved(waiting: str, maya: TestClient) -> str:
    assert decide(maya, waiting).status_code == 200
    return waiting


def withdraw(client: TestClient, request_id: str):
    return client.post(f"{REQUESTS}/{request_id}/withdraw")


def change(client: TestClient, old_id: str, first: str, last: str, leave_type: str = "annual"):
    """Prepare and send new dates, as the form does. Returns the refusal, or the sent request."""
    body = {"leave_type": leave_type, "start_date": first, "end_date": last, "replaces_id": old_id}
    drafted = client.post(REQUESTS, json=body)
    return submit(client, drafted.json()["id"]) if drafted.status_code == 201 else drafted


def status(client: TestClient, request_id: str) -> str:
    return client.get(f"{REQUESTS}/{request_id}").json()["status"]


def days(client: TestClient) -> tuple[int, int, int]:
    """Used, reserved and remaining annual days. Sara starts with 23."""
    balance = client.get("/api/me/leave-balance?year=2027").json()["balances"][0]
    return balance["used_days"], balance["reserved_days"], balance["remaining_days"]


# Withdrawing


def test_withdrawing_gives_reserved_days_back(session: Session, sara: TestClient, waiting: str):
    assert days(sara) == (0, 3, 20)

    response = withdraw(sara, waiting)

    assert (response.status_code, response.json()["status"]) == (200, "withdrawn")
    assert days(sara) == (0, 0, 23)
    record = session.scalars(select(AuditRecord).filter_by(action="leave_request.withdraw")).one()
    assert (record.record_id, record.result) == (UUID(waiting), "allowed")


def test_approved_leave_can_be_withdrawn_before_it_starts(sara: TestClient, approved: str):
    assert days(sara) == (3, 0, 20)

    assert withdraw(sara, approved).status_code == 200

    assert days(sara) == (0, 0, 23)


@pytest.mark.parametrize("today", [date(2027, 2, 1), date(2027, 3, 1)])
def test_leave_that_has_started_stays(sara: TestClient, approved: str, on, today: date):
    on(today)

    response = withdraw(sara, approved)

    assert (response.status_code, response.json()["error"]["code"]) == (409, "leave_started")
    assert status(sara, approved) == "approved"


def test_withdrawn_is_final(sara: TestClient, maya: TestClient, waiting: str):
    withdraw(sara, waiting)

    assert withdraw(sara, waiting).status_code == 409
    assert decide(maya, waiting).status_code == 409
    assert change(sara, waiting, "2027-02-08", "2027-02-09").json()["error"]["code"] == (
        "cannot_change"
    )


def test_only_the_requester_can_withdraw_or_change(sign_in: SignIn, sara, waiting: str):
    for name in ("omar", "maya", "hana", "alex"):
        client = sign_in(name)
        assert withdraw(client, waiting).status_code == 404
        assert change(client, waiting, "2027-02-08", "2027-02-09").status_code == 404
    assert status(sara, waiting) == "pending_approval"


# Changing the dates


def test_new_dates_replace_a_waiting_request_at_once(sara: TestClient, waiting: str):
    # They overlap the old dates, which must not count against them.
    response = change(sara, waiting, "2027-02-02", "2027-02-05")

    assert response.status_code == 200, response.text
    new = response.json()
    assert new["status"] == "pending_approval"
    assert new["replaces"] == {
        "id": waiting,
        "start_date": "2027-02-01",
        "end_date": "2027-02-03",
    }
    assert status(sara, waiting) == "withdrawn"
    assert days(sara) == (0, 4, 19)


def test_approved_leave_stands_until_the_new_dates_are_approved(
    sara: TestClient, maya: TestClient, approved: str
):
    new = change(sara, approved, "2027-02-02", "2027-02-05").json()

    # Only one of the two will happen, so only the longer one counts: 4 days, not 7.
    assert status(sara, approved) == "approved"
    assert days(sara) == (3, 1, 19)

    decide(maya, new["id"])

    assert status(sara, approved) == "withdrawn"
    assert status(sara, new["id"]) == "approved"
    assert days(sara) == (4, 0, 19)


def test_a_shorter_change_never_shows_more_days_than_are_free(sara, approved: str):
    change(sara, approved, "2027-02-02", "2027-02-02")

    assert days(sara) == (3, 0, 20)


@pytest.mark.parametrize("end", ["rejected", "withdrawn"])
def test_a_refused_change_leaves_approved_leave_as_it_was(
    session: Session, sara: TestClient, maya: TestClient, approved: str, end: str
):
    before = sara.get(f"{REQUESTS}/{approved}").json()
    new = change(sara, approved, "2027-02-08", "2027-02-09").json()["id"]

    ended = decide(maya, new, "rejected") if end == "rejected" else withdraw(sara, new)

    assert ended.status_code == 200
    assert sara.get(f"{REQUESTS}/{approved}").json() == before
    assert days(sara) == (3, 0, 20)


def test_all_days_can_move_to_new_dates(sara: TestClient, maya: TestClient):
    # 23 days need the 3 carried ones, so both start before 31 March.
    old = ask(sara, "2027-02-01", "2027-03-04")["id"]
    decide(maya, old)

    new = change(sara, old, "2027-02-02", "2027-03-05")

    assert new.status_code == 200, new.text
    assert days(sara) == (23, 0, 0)
    assert decide(maya, new.json()["id"]).status_code == 200


def test_new_dates_must_follow_the_rules(sara: TestClient, approved: str):
    ask(sara, "2027-02-08", "2027-02-09")

    refused = {
        "overlapping_request": change(sara, approved, "2027-02-09", "2027-02-10"),
        "insufficient_balance": change(sara, approved, "2027-04-01", "2027-06-30"),
        "cannot_change": change(sara, approved, "2027-02-01", "2027-02-03"),  # The same dates
    }

    assert {code: r.json()["error"]["code"] for code, r in refused.items()} == {
        code: code for code in refused
    }
    assert all(r.status_code == 422 for r in refused.values())


def test_the_leave_type_can_not_change(sara: TestClient, waiting: str):
    response = change(sara, waiting, "2027-02-08", "2027-02-09", "sick")

    assert response.status_code == 422
    assert "leave_type" in response.json()["error"]["fields"]


def test_only_one_change_can_wait(sara: TestClient, approved: str):
    waiting_change = change(sara, approved, "2027-02-08", "2027-02-09").json()["id"]

    # Neither the approved leave nor the waiting change can get a second change.
    for request_id in (approved, waiting_change):
        response = change(sara, request_id, "2027-02-10", "2027-02-11")
        assert response.json()["error"]["code"] == "cannot_change"


def test_leave_that_has_started_can_not_be_changed(
    sara: TestClient, maya: TestClient, approved: str, on
):
    waiting_change = change(sara, approved, "2027-02-08", "2027-02-09").json()["id"]
    on(date(2027, 2, 1))

    too_late = decide(maya, waiting_change)

    assert (too_late.status_code, too_late.json()["error"]["code"]) == (409, "leave_started")
    assert status(sara, approved) == "approved"
    assert decide(maya, waiting_change, "rejected").status_code == 200
    assert change(sara, approved, "2027-02-10", "2027-02-11").status_code == 422


def test_checking_a_change_saves_nothing(session: Session, sara: TestClient, waiting: str):
    before = len(session.scalars(select(LeaveRequest)).all())
    body = {"leave_type": "annual", "start_date": "2027-02-02", "end_date": "2027-02-04"}

    alone = sara.post(f"{REQUESTS}/check", json=body).json()
    as_change = sara.post(f"{REQUESTS}/check", json={**body, "replaces_id": waiting}).json()

    assert [p["code"] for p in alone["problems"]] == ["overlapping_request"]
    assert as_change["allowed"] is True
    assert len(session.scalars(select(LeaveRequest)).all()) == before


def test_a_decision_made_meanwhile_stops_the_change(
    sara: TestClient, maya: TestClient, waiting: str
):
    body = {"leave_type": "annual", "start_date": "2027-02-08", "end_date": "2027-02-09"}
    drafted = sara.post(REQUESTS, json={**body, "replaces_id": waiting}).json()["id"]
    decide(maya, waiting, "rejected")

    assert submit(sara, drafted).json()["error"]["code"] == "cannot_change"


def test_the_screen_is_told_what_is_possible(sara: TestClient, waiting: str, maya, on):
    def actions() -> list[str]:
        return sara.get(f"{REQUESTS}/{waiting}").json()["actions"]

    assert actions() == ["withdraw", "change_dates"]
    assert maya.get(f"{REQUESTS}/{waiting}").json()["actions"] == ["decide"]

    decide(maya, waiting)
    assert actions() == ["withdraw", "change_dates"]
    on(date(2027, 2, 1))
    assert actions() == []


def test_a_change_is_checked_against_the_balance_again(
    session: Session, sara: TestClient, maya: TestClient, approved: str
):
    new = change(sara, approved, "2027-02-08", "2027-02-12").json()["id"]
    requester = session.get_one(LeaveRequest, UUID(new)).requester_id
    allowance = session.scalars(
        select(LeaveAllowance).filter_by(employee_id=requester, leave_type="annual", year=2027)
    ).one()
    allowance.allowance_days, allowance.carried_days = 4, 0
    session.commit()

    assert decide(maya, new).json()["error"]["code"] == "insufficient_balance"
    allowance.allowance_days = 5  # Exactly the new days: the old 3 don't count as well.
    session.commit()
    assert decide(maya, new).status_code == 200
