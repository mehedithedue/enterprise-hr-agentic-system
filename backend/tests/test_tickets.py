"""The made-up company starts with HR-2026-0001 from Priya and HR-2026-0002 from Noah."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult
from tests.conftest import SignIn

FindId = Callable[[str], str]
TICKETS = "/api/tickets"


@pytest.fixture(autouse=True)
def last_day_of_2026(on):
    on(date(2026, 12, 31))


def create(client: TestClient, summary: str = "My summary is missing.", category: str = "payroll"):
    return client.post(TICKETS, json={"category": category, "summary": summary})


def references(client: TestClient) -> list[str]:
    return [ticket["reference"] for ticket in client.get(TICKETS).json()["items"]]


def test_a_new_ticket_gets_the_next_number(sign_in: SignIn, employee_id: FindId):
    sara = sign_in("sara")

    response = create(sara, "  My December summary is missing. ")

    assert response.status_code == 201
    ticket = response.json()
    assert sara.get(TICKETS).json()["items"] == [ticket]
    assert ticket.pop("created_at").endswith("Z")
    assert sara.get(f"{TICKETS}/{ticket.pop('id')}").status_code == 200
    assert ticket == {
        "reference": "HR-2026-0003",
        "requester": {"id": employee_id("sara"), "name": "Sara Khan"},
        "category": "payroll",
        "summary": "My December summary is missing.",
        "status": "open",
        "reply": None,
    }


def test_numbers_start_again_each_year(sign_in: SignIn, on):
    on(date(2027, 1, 4))

    assert create(sign_in("sara")).json()["reference"] == "HR-2027-0001"


def test_tickets_at_the_same_moment_get_different_numbers(sign_in: SignIn):
    people = [sign_in("sara"), sign_in("omar"), sign_in("maya")]

    with ThreadPoolExecutor(3) as pool:
        made = [response.json()["reference"] for response in pool.map(create, people)]

    assert sorted(made) == ["HR-2026-0003", "HR-2026-0004", "HR-2026-0005"]


@pytest.mark.parametrize(
    "body",
    [
        {"category": "payroll", "summary": "   "},
        {"category": "payroll", "summary": "x" * 1001},
        {"category": "salary", "summary": "Please raise it."},
        {"category": "payroll", "summary": "Hello", "status": "resolved"},
        {"category": "payroll", "summary": "Hello", "employee_id": str(uuid4())},
    ],
)
def test_a_wrong_ticket_is_refused(sign_in: SignIn, body: dict):
    sara = sign_in("sara")

    assert sara.post(TICKETS, json=body).status_code == 422
    assert references(sara) == []


def test_people_see_their_own_tickets_and_hr_sees_all(sign_in: SignIn):
    create(sign_in("sara"))

    assert references(sign_in("sara")) == ["HR-2026-0003"]
    assert references(sign_in("maya")) == []  # Not even her direct reports'
    # The newest first
    assert references(sign_in("hana"))[0] == "HR-2026-0003"
    assert len(references(sign_in("hana"))) == 3


def test_nobody_else_can_open_a_ticket(session: Session, sign_in: SignIn):
    ticket = create(sign_in("sara")).json()["id"]

    answers = [
        sign_in(name).get(f"{TICKETS}/{ticket}").status_code
        for name in ("hana", "omar", "maya", "alex")
    ]

    assert answers == [200, 404, 404, 404]
    assert sign_in("sara").get(f"{TICKETS}/{uuid4()}").status_code == 404
    denied = select(AuditRecord).filter_by(action="ticket.read", result=AuditResult.DENIED)
    assert len(session.scalars(denied).all()) == 4


def test_hr_answers_and_the_person_sees_it(session: Session, sign_in: SignIn):
    sara, hana = sign_in("sara"), sign_in("hana")
    url = f"{TICKETS}/{create(sara).json()['id']}"

    hana.patch(url, json={"status": "in_progress"})
    response = hana.patch(url, json={"status": "resolved", "reply": " It is there now. "})

    assert response.status_code == 200
    seen = sara.get(url).json()
    assert (seen["status"], seen["reply"]) == ("resolved", "It is there now.")
    records = session.scalars(
        select(AuditRecord).where(AuditRecord.action.startswith("ticket.")).order_by(AuditRecord.at)
    ).all()
    # What changed, never the words themselves
    assert [(r.action, r.reason) for r in records] == [
        ("ticket.create", None),
        ("ticket.update", "status"),
        ("ticket.update", "status, reply"),
    ]


def test_only_hr_can_answer(sign_in: SignIn):
    url = f"{TICKETS}/{create(sign_in('sara')).json()['id']}"

    answers = [
        sign_in(name).patch(url, json={"status": "resolved"}).status_code
        for name in ("sara", "omar", "maya", "alex")
    ]

    assert answers == [403, 403, 403, 403]
    assert sign_in("sara").get(url).json()["status"] == "open"
