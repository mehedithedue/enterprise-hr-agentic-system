"""What HR does with leave, and what a manager sees. Today is Monday 4 January 2027."""

from collections.abc import Callable
from datetime import date
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult, LeaveAllowance, LeaveRequest
from tests.conftest import SignIn
from tests.test_leave_changes import change
from tests.test_leave_decisions import decide
from tests.test_leave_requests import REQUESTS, ask

FindId = Callable[[str], str]


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


@pytest.fixture
def hana(sign_in: SignIn) -> TestClient:
    return sign_in("hana")


@pytest.fixture
def waiting(sign_in: SignIn) -> str:
    """Sara's request for 3 days, waiting for Maya."""
    return ask(sign_in("sara"), "2027-02-01", "2027-02-03")["id"]


@pytest.fixture
def unassigned(sign_in: SignIn) -> str:
    """Maya's own request. Nobody can decide it until HR chooses someone."""
    sent = ask(sign_in("maya"), "2027-02-01", "2027-02-03")
    assert sent["status"] == "submitted"
    return sent["id"]


def override(client: TestClient, request_id: str, decision: str, reason: str = "A family matter"):
    body = {"decision": decision, "reason": reason}
    return client.post(f"{REQUESTS}/{request_id}/override", json=body)


def assign(client: TestClient, request_id: str, person_id: str):
    return client.post(f"{REQUESTS}/{request_id}/approver", json={"approver_id": person_id})


def names(client: TestClient, scope: str) -> list[str]:
    items = client.get(f"{REQUESTS}?scope={scope}").json()["items"]
    return [item["requester"]["name"] for item in items]


# Choosing an approver


def test_hr_assigns_someone_who_then_decides(
    hana: TestClient, sign_in: SignIn, unassigned: str, employee_id: FindId
):
    choices = hana.get(f"{REQUESTS}/{unassigned}/approvers").json()["items"]
    assert choices == [{"id": employee_id("hana"), "name": "Hana Sato"}]

    response = assign(hana, unassigned, employee_id("hana"))

    assert response.status_code == 200
    assert response.json()["status"] == "pending_approval"
    assert response.json()["approver"]["name"] == "Hana Sato"
    assert decide(hana, unassigned).json()["status"] == "approved"


def test_only_someone_who_can_decide_can_be_assigned(
    hana: TestClient, unassigned: str, employee_id: FindId
):
    # Maya asked, Sara's role never decides, Daniel has no account, and the last doesn't exist.
    people = [employee_id("maya"), employee_id("sara"), employee_id("daniel"), str(uuid4())]

    for person in people:
        response = assign(hana, unassigned, person)
        assert response.status_code == 422
        assert "approver_id" in response.json()["error"]["fields"]
    assert hana.get(f"{REQUESTS}/{unassigned}").json()["status"] == "submitted"


def test_a_request_that_has_an_approver_can_not_be_assigned(
    hana: TestClient, waiting: str, employee_id: FindId
):
    assert assign(hana, waiting, employee_id("hana")).status_code == 409


def test_nobody_else_can_assign(sign_in: SignIn, unassigned: str, employee_id: FindId):
    for name in ("sara", "maya", "alex"):
        client = sign_in(name)
        assert assign(client, unassigned, employee_id("hana")).status_code == 403
        assert client.get(f"{REQUESTS}/{unassigned}/approvers").status_code == 403


# Overriding


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_hr_overrides_with_a_reason(
    session: Session, hana: TestClient, waiting: str, decision: str
):
    response = override(hana, waiting, decision, "  Maya can't be reached. ")

    assert response.status_code == 200
    saved = response.json()
    assert saved["status"] == decision
    assert saved["decision"]["decided_by"]["name"] == "Hana Sato"
    assert saved["decision"]["comment"] == "Maya can't be reached."
    assert saved["decision"]["is_override"] is True
    record = session.scalars(select(AuditRecord).filter_by(action="leave_request.override")).one()
    assert record.result == AuditResult.ALLOWED
    assert record.reason == f"pending_approval to {decision}: Maya can't be reached."


@pytest.mark.parametrize("reason", ["", "   "])
def test_an_override_without_a_reason_is_refused(hana: TestClient, waiting: str, reason: str):
    response = override(hana, waiting, "approved", reason)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "reason_required"
    assert hana.get(f"{REQUESTS}/{waiting}").json()["status"] == "pending_approval"


def test_only_hr_overrides_and_never_their_own(session: Session, sign_in: SignIn, waiting: str):
    hana = sign_in("hana")
    hanas = ask(hana, "2027-02-01", "2027-02-03")["id"]

    for name in ("sara", "maya", "alex"):
        assert override(sign_in(name), waiting, "approved").status_code == 403
    assert override(hana, hanas, "approved").status_code == 403
    denied = select(AuditRecord).filter_by(
        action="leave_request.override", result=AuditResult.DENIED
    )
    assert len(session.scalars(denied).all()) == 4


def test_hr_changes_a_decision_in_both_directions(hana, sign_in: SignIn, waiting: str):
    decide(sign_in("maya"), waiting)

    assert override(hana, waiting, "approved").status_code == 409  # It already is
    assert override(hana, waiting, "rejected").json()["status"] == "rejected"
    assert override(hana, waiting, "approved").json()["status"] == "approved"


def test_a_decision_stays_once_the_leave_has_started(hana, sign_in: SignIn, waiting: str, on):
    decide(sign_in("maya"), waiting)
    on(date(2027, 2, 1))

    response = override(hana, waiting, "rejected")

    assert (response.status_code, response.json()["error"]["code"]) == (409, "leave_started")


def test_rejected_leave_must_follow_the_rules_again(hana, sign_in: SignIn, waiting: str):
    decide(sign_in("maya"), waiting, "rejected")
    ask(sign_in("sara"), "2027-02-03", "2027-02-04")

    response = override(hana, waiting, "approved")

    assert response.json()["error"] == {
        "code": "overlapping_request",
        "message": "Sara Khan already asked for leave from February 3 to February 4.",
    }


def test_hr_can_not_approve_more_days_than_are_left(session: Session, hana, waiting: str):
    request = session.get_one(LeaveRequest, UUID(waiting))
    allowance = session.scalars(
        select(LeaveAllowance).filter_by(
            employee_id=request.requester_id, leave_type="annual", year=2027
        )
    ).one()
    allowance.allowance_days, allowance.carried_days = 2, 0
    session.commit()

    assert override(hana, waiting, "approved").json()["error"]["code"] == "insufficient_balance"
    assert override(hana, waiting, "rejected").status_code == 200


def test_a_request_without_an_approver_is_assigned_and_not_overridden(hana, unassigned: str):
    assert override(hana, unassigned, "approved").status_code == 409


def test_an_override_of_new_dates_replaces_the_old_leave(hana, sign_in: SignIn, waiting: str):
    sara, maya = sign_in("sara"), sign_in("maya")
    decide(maya, waiting)
    new = change(sara, waiting, "2027-02-02", "2027-02-04").json()["id"]
    decide(maya, new, "rejected")

    assert override(hana, new, "approved").status_code == 200

    assert sara.get(f"{REQUESTS}/{waiting}").json()["status"] == "withdrawn"


# Lists


def test_a_manager_sees_only_direct_reports_leave(sign_in: SignIn, hana, waiting: str, on):
    maya = sign_in("maya")

    # The soonest first. Chloe and Liam report to Daniel. Sara's 2026 leave is over.
    assert names(maya, "team") == ["Sara Khan", "Omar Haddad", "Priya Nair"]
    decide(maya, waiting, "rejected")
    assert names(maya, "team") == ["Omar Haddad", "Priya Nair"]
    assert names(hana, "team") == []
    for name in ("sara", "alex"):
        assert sign_in(name).get(f"{REQUESTS}?scope=team").status_code == 404


def test_hr_sees_every_request_that_was_sent(session: Session, sign_in: SignIn, hana, waiting):
    sent = hana.get(f"{REQUESTS}?scope=all").json()["items"]

    assert len(sent) == len(session.scalars(select(LeaveRequest)).all()) == 8
    starts = [request["start_date"] for request in sent]
    assert starts == sorted(starts, reverse=True)
    for name in ("sara", "maya", "alex"):
        assert sign_in(name).get(f"{REQUESTS}?scope=all").status_code == 404


def test_hr_is_told_what_is_possible(sign_in: SignIn, hana, waiting: str, unassigned: str):
    def actions(request_id: str) -> list[str]:
        return hana.get(f"{REQUESTS}/{request_id}").json()["actions"]

    assert actions(unassigned) == ["assign_approver"]
    assert actions(waiting) == ["override_approve", "override_reject"]
    decide(sign_in("maya"), waiting)
    assert actions(waiting) == ["override_reject"]
