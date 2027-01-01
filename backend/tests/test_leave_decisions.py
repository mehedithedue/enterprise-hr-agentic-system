"""Today is Monday 4 January 2027. Sara and Omar report to Maya."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult, LeaveAllowance, LeaveRequest
from tests.conftest import SignIn
from tests.test_leave_requests import REQUESTS, ask

FindId = Callable[[str], str]


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


@pytest.fixture
def waiting(sign_in: SignIn) -> str:
    """Sara's request for 3 days, waiting for Maya."""
    return ask(sign_in("sara"), "2027-02-01", "2027-02-03")["id"]


def decide(client: TestClient, request_id: str, decision: str = "approved", **extra: object):
    return client.post(f"{REQUESTS}/{request_id}/decision", json={"decision": decision, **extra})


def sara_sees(sign_in: SignIn, request_id: str) -> tuple[dict, dict]:
    """The request and the annual balance, as Sara's screen gets them."""
    sara = sign_in("sara")
    request = next(r for r in sara.get(REQUESTS).json()["items"] if r["id"] == request_id)
    return request, sara.get("/api/me/leave-balance?year=2027").json()["balances"][0]


def test_the_approver_approves_and_the_employee_sees_it(
    session: Session, sign_in: SignIn, waiting: str, employee_id: FindId
):
    response = decide(sign_in("maya"), waiting, comment="  Enjoy the snow. ")

    assert response.status_code == 200
    request, balance = sara_sees(sign_in, waiting)
    assert request.pop("actions") == ["withdraw", "change_dates"]  # Maya can do neither
    assert request == {k: v for k, v in response.json().items() if k != "actions"}
    assert request["status"] == "approved"
    assert request["decision"].pop("decided_at").endswith("Z")
    assert request["decision"] == {
        "decided_by": {"id": employee_id("maya"), "name": "Maya Chen"},
        "comment": "Enjoy the snow.",
        "is_override": False,
    }
    assert (balance["used_days"], balance["reserved_days"]) == (3, 0)
    record = session.scalars(select(AuditRecord).filter_by(action="leave_request.decide")).one()
    assert (record.result, record.reason) == (AuditResult.ALLOWED, "approved")
    assert (record.actor_id, record.record_id) == (UUID(employee_id("maya")), UUID(waiting))


def test_rejecting_gives_the_days_back(sign_in: SignIn, waiting: str):
    decide(sign_in("maya"), waiting, "rejected")

    request, balance = sara_sees(sign_in, waiting)

    assert request["status"] == "rejected"
    assert request["decision"]["comment"] is None
    assert (balance["used_days"], balance["reserved_days"]) == (0, 0)


def test_only_the_named_approver_can_decide(session: Session, sign_in: SignIn, waiting: str):
    hanas = ask(sign_in("hana"), "2027-02-01", "2027-02-03")["id"]

    # Sara, Omar and Alex may never decide. Hana may, but not on a request given to Maya.
    answers = {
        name: decide(sign_in(name), waiting).status_code
        for name in ("sara", "omar", "alex", "hana")
    }

    assert answers == {"sara": 403, "omar": 403, "alex": 403, "hana": 404}
    assert decide(sign_in("hana"), hanas).status_code == 403  # Never your own
    assert decide(sign_in("maya"), str(uuid4())).status_code == 404
    denied = select(AuditRecord).filter_by(action="leave_request.decide", result=AuditResult.DENIED)
    assert len(session.scalars(denied).all()) == 6
    assert sara_sees(sign_in, waiting)[0]["status"] == "pending_approval"


@pytest.mark.parametrize("second", ["approved", "rejected"])
def test_a_decision_is_final(sign_in: SignIn, waiting: str, second: str):
    maya = sign_in("maya")
    decide(maya, waiting)

    response = decide(maya, waiting, second)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_status_change"
    assert sara_sees(sign_in, waiting)[0]["status"] == "approved"


def test_two_decisions_at_the_same_moment_save_one(sign_in: SignIn, waiting: str):
    maya = sign_in("maya")

    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda d: decide(maya, waiting, d), ["approved", "rejected"]))

    assert sorted(a.status_code for a in answers) == [200, 409]
    saved = next(a for a in answers if a.status_code == 200).json()["status"]
    assert sara_sees(sign_in, waiting)[0]["status"] == saved


def test_a_request_without_an_approver_waits_for_hr(sign_in: SignIn):
    maya = sign_in("maya")
    mayas = ask(maya, "2027-02-01", "2027-02-03")["id"]

    assert decide(sign_in("hana"), mayas).status_code == 404
    assert decide(maya, mayas).status_code == 403
    assert maya.get(f"{REQUESTS}/{mayas}").json()["status"] == "submitted"


def test_the_balance_is_checked_again(session: Session, sign_in: SignIn, waiting: str):
    request = session.get_one(LeaveRequest, UUID(waiting))
    allowance = session.scalars(
        select(LeaveAllowance).filter_by(
            employee_id=request.requester_id, leave_type="annual", year=2027
        )
    ).one()
    allowance.allowance_days, allowance.carried_days = 2, 0
    session.commit()
    maya = sign_in("maya")

    refused = decide(maya, waiting)

    assert refused.status_code == 422
    assert refused.json()["error"] == {
        "code": "insufficient_balance",
        "message": "Sara Khan no longer has enough days for this request.",
    }
    assert decide(maya, waiting, "rejected").status_code == 200


def test_all_of_a_balance_can_be_approved(sign_in: SignIn):
    # The request's own days must not be counted twice: 24 weekdays, less Family Day, is 23.
    request_id = ask(sign_in("sara"), "2027-02-01", "2027-03-04")["id"]

    assert decide(sign_in("maya"), request_id).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"decision": "withdrawn"},
        {},
        {"decision": "approved", "decided_by_id": str(uuid4())},
        {"decision": "approved", "comment": "x" * 501},
    ],
)
def test_a_wrong_decision_is_refused(sign_in: SignIn, waiting: str, body: dict):
    response = sign_in("maya").post(f"{REQUESTS}/{waiting}/decision", json=body)

    assert response.status_code == 422


def test_an_approver_sees_only_requests_waiting_for_them(sign_in: SignIn, waiting: str):
    maya = sign_in("maya")

    def names() -> list[str]:
        items = maya.get(f"{REQUESTS}?scope=assigned").json()["items"]
        return [r["requester"]["name"] for r in items]

    # The soonest leave first. Chloe's waits for Daniel, and Priya's is already approved.
    assert names() == ["Sara Khan", "Omar Haddad"]
    decide(maya, waiting)
    assert names() == ["Omar Haddad"]
    assert sign_in("hana").get(f"{REQUESTS}?scope=assigned").json()["items"] == []
    assert sign_in("sara").get(f"{REQUESTS}?scope=assigned").status_code == 403
