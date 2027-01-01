"""Today is Monday 4 January 2027. Sara reports to Maya."""

from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient

from tests.conftest import SignIn
from tests.test_leave_changes import change, withdraw
from tests.test_leave_decisions import decide
from tests.test_leave_hr import assign, override
from tests.test_leave_requests import ask

FindId = Callable[[str], str]


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


def notes(client: TestClient) -> list[dict]:
    return client.get("/api/notifications").json()["items"]


def texts(client: TestClient) -> list[str]:
    return [note["text"] for note in notes(client)]


def test_a_decision_tells_the_employee_once(sign_in: SignIn):
    sara, maya = sign_in("sara"), sign_in("maya")

    request_id = ask(sara, "2027-02-01", "2027-02-03")["id"]
    assert texts(maya) == ["Sara Khan asks for annual leave, February 1 to February 3."]
    assert texts(sara) == []

    decide(maya, request_id)

    assert texts(sara) == ["Maya Chen approved your annual leave, February 1 to February 3."]
    assert len(texts(maya)) == 1


def test_a_refused_decision_tells_nobody(sign_in: SignIn):
    sara = sign_in("sara")
    request_id = ask(sara, "2027-02-01", "2027-02-03")["id"]

    decide(sign_in("hana"), request_id)

    assert texts(sara) == []


def test_the_approver_hears_about_changes_and_withdrawals(sign_in: SignIn):
    sara, maya = sign_in("sara"), sign_in("maya")
    first = ask(sara, "2027-02-01", "2027-02-03")["id"]

    second = change(sara, first, "2027-02-04", "2027-02-04").json()["id"]
    withdraw(sara, second)

    assert texts(maya)[:2] == [
        "Sara Khan withdrew their annual leave, February 4.",
        "Sara Khan asks for other dates for annual leave: "
        "February 4 instead of February 1 to February 3.",
    ]


def test_an_override_tells_the_employee_and_the_approver(sign_in: SignIn):
    sara, maya = sign_in("sara"), sign_in("maya")
    request_id = ask(sara, "2027-02-01", "2027-02-01")["id"]

    override(sign_in("hana"), request_id, "rejected")

    assert texts(sara) == ["Hana Sato rejected your annual leave, February 1."]
    assert texts(maya)[0] == "Hana Sato from HR rejected Sara Khan's annual leave, February 1."


def test_nobody_is_told_about_their_own_action(sign_in: SignIn, employee_id: FindId):
    maya, hana = sign_in("maya"), sign_in("hana")
    request_id = ask(maya, "2027-02-01", "2027-02-03")["id"]

    assign(hana, request_id, employee_id("hana"))

    assert (texts(hana), texts(maya)) == ([], [])


def test_you_read_only_your_own(sign_in: SignIn):
    sara, maya = sign_in("sara"), sign_in("maya")
    ask(sara, "2027-02-01", "2027-02-03")
    note = notes(maya)[0]
    assert note["read"] is False

    assert sara.post(f"/api/notifications/{note['id']}/read").status_code == 404
    assert notes(maya)[0]["read"] is False
    assert maya.post(f"/api/notifications/{note['id']}/read").status_code == 204
    assert notes(maya)[0]["read"] is True
    assert maya.post(f"/api/notifications/{note['id']}/read").status_code == 204
