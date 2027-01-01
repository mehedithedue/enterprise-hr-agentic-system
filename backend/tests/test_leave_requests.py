"""Today is Monday 4 January 2027 unless a test says otherwise. Sara has 20 + 3 annual days."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Account,
    AuditRecord,
    AuditResult,
    Employee,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    Role,
)
from app.services.leave_rules import LeaveRules
from tests.conftest import SignIn

FindId = Callable[[str], str]
REQUESTS = "/api/leave-requests"


@pytest.fixture(autouse=True)
def first_monday(on):
    on(date(2027, 1, 4))


def dates(first: str, last: str, leave_type: str = "annual") -> dict[str, str]:
    return {"leave_type": leave_type, "start_date": first, "end_date": last}


def check(client: TestClient, first: str, last: str, leave_type: str = "annual") -> dict:
    response = client.post(f"{REQUESTS}/check", json=dates(first, last, leave_type))
    assert response.status_code == 200, response.text
    return response.json()


def codes(client: TestClient, first: str, last: str, leave_type: str = "annual") -> list[str]:
    return [p["code"] for p in check(client, first, last, leave_type)["problems"]]


def draft(client: TestClient, first: str, last: str, leave_type: str = "annual") -> str:
    response = client.post(REQUESTS, json=dates(first, last, leave_type))
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "draft"
    return response.json()["id"]


def submit(client: TestClient, request_id: str, key: str | None = None):
    headers = {"Idempotency-Key": key or str(uuid4())}
    return client.post(f"{REQUESTS}/{request_id}/submit", headers=headers)


def ask(client: TestClient, first: str, last: str, leave_type: str = "annual") -> dict:
    """Prepare and send, as the form does."""
    response = submit(client, draft(client, first, last, leave_type))
    assert response.status_code == 200, response.text
    return response.json()


def reserved(client: TestClient) -> int:
    balance = client.get("/api/me/leave-balance?year=2027").json()["balances"][0]
    return balance["reserved_days"]


@pytest.fixture
def book(session: Session, employee_id: FindId):
    """Puts approved annual leave straight into the database."""

    def add(who: str, first: date, last: date, working_days: int) -> None:
        requester = session.get_one(Employee, UUID(employee_id(who)))
        session.add(
            LeaveRequest(
                requester_id=requester.id,
                leave_type=LeaveType.ANNUAL,
                start_date=first,
                end_date=last,
                working_days=working_days,
                status=LeaveStatus.APPROVED,
                decided_by_id=UUID(employee_id("hana")),
                decided_at=datetime(2027, 1, 2, tzinfo=UTC),
            )
        )
        session.commit()

    return add


# Counting days


@pytest.mark.parametrize(
    ("first", "last", "days"),
    [
        ("2027-01-06", "2027-01-06", 1),  # One day counts
        ("2027-01-08", "2027-01-11", 2),  # Friday to Monday
        ("2027-01-29", "2027-02-02", 3),  # Over the end of a month
        ("2027-02-12", "2027-02-16", 2),  # Family Day is the Monday
        ("2027-03-25", "2027-03-30", 3),  # Good Friday, then a weekend
    ],
)
def test_weekends_and_holidays_do_not_count(sign_in: SignIn, first: str, last: str, days: int):
    assert check(sign_in("sara"), first, last) == {
        "working_days": days,
        "allowed": True,
        "problems": [],
    }


# Checking


def test_checking_saves_nothing(session: Session, sign_in: SignIn):
    before = len(session.scalars(select(LeaveRequest)).all())

    check(sign_in("sara"), "2027-02-01", "2027-02-03")

    assert len(session.scalars(select(LeaveRequest)).all()) == before


def test_more_days_than_the_balance_is_refused_with_the_numbers(sign_in: SignIn):
    # 1 February to 5 March is 25 weekdays, less Family Day. Sara has 23.
    answer = check(sign_in("sara"), "2027-02-01", "2027-03-05")

    assert answer["allowed"] is False
    assert answer["problems"] == [
        {
            "code": "insufficient_balance",
            "message": "You have 23 annual days left and this request needs 24.",
        }
    ]


def test_waiting_days_can_not_be_asked_for_twice(sign_in: SignIn):
    sara = sign_in("sara")
    ask(sara, "2027-02-01", "2027-02-26")  # 19 days, so 4 of 23 are left

    assert codes(sara, "2027-03-01", "2027-03-04") == []
    assert codes(sara, "2027-03-01", "2027-03-05") == ["insufficient_balance"]


def test_carried_days_can_not_pay_for_leave_after_31_march(sign_in: SignIn):
    sara = sign_in("sara")

    # 20 weekdays in June, then 21.
    assert codes(sara, "2027-06-01", "2027-06-28") == []
    problems = check(sara, "2027-06-01", "2027-06-29")["problems"]

    assert [p["message"] for p in problems] == [
        "You have 20 annual days left for these dates and this request needs 21. "
        "Days carried from last year only count for leave up to March 31."
    ]


def test_leave_over_31_march_uses_carried_days_for_its_first_part(sign_in: SignIn):
    sara = sign_in("sara")

    # Tuesday 30 March to Wednesday 28 April is 22 days: 2 in March can be carried ones.
    assert codes(sara, "2027-03-30", "2027-04-28") == []
    assert codes(sara, "2027-03-30", "2027-04-29") == ["insufficient_balance"]


def test_a_year_without_an_allowance_is_refused(sign_in: SignIn):
    sara = sign_in("sara")

    assert codes(sara, "2028-02-01", "2028-02-02") == ["insufficient_balance"]
    assert codes(sara, "2028-02-01", "2028-02-02", "unpaid") == []


@pytest.mark.parametrize("last", ["2027-02-08", "2027-02-10", "2027-02-26"])
def test_overlapping_leave_is_refused(sign_in: SignIn, last: str):
    # Omar is already waiting for 8 to 10 February.
    problems = check(sign_in("omar"), "2027-02-05", last, "unpaid")["problems"]

    assert problems == [
        {
            "code": "overlapping_request",
            "message": "You already asked for leave from February 8 to February 10.",
        }
    ]


def test_leave_beside_other_leave_is_fine(sign_in: SignIn):
    omar = sign_in("omar")

    assert codes(omar, "2027-02-04", "2027-02-05") == []
    assert codes(omar, "2027-02-11", "2027-02-12") == []


def test_rejected_leave_does_not_block_the_same_dates(session: Session, sign_in: SignIn):
    request = session.scalars(select(LeaveRequest).filter_by(status=LeaveStatus.REJECTED)).one()
    account = session.scalars(select(Account).filter_by(email="omar@example.com")).one()
    request.requester_id = account.employee_id
    session.commit()

    assert codes(sign_in("omar"), "2027-02-16", "2027-02-19") == []


@pytest.mark.parametrize(
    ("leave_type", "first", "problems"),
    [
        ("annual", "2027-01-04", []),
        ("annual", "2027-01-03", ["date_in_past"]),
        ("unpaid", "2027-01-03", ["date_in_past"]),
        ("sick", "2027-01-05", []),
        ("sick", "2027-01-04", []),
        ("sick", "2027-01-03", ["date_in_past"]),
    ],
)
def test_only_sick_leave_can_start_up_to_7_days_ago(
    sign_in: SignIn, on, leave_type: str, first: str, problems: list[str]
):
    on(date(2027, 1, 11) if leave_type == "sick" else date(2027, 1, 4))

    assert codes(sign_in("sara"), first, "2027-01-06", leave_type) == problems


def test_every_problem_is_listed_at_once(sign_in: SignIn):
    assert codes(sign_in("sara"), "2027-01-02", "2027-01-03") == ["date_in_past", "no_working_days"]


def test_leave_can_not_cross_the_year_end(sign_in: SignIn):
    assert codes(sign_in("sara"), "2027-12-30", "2028-01-04") == ["crosses_year_end"]


def test_the_last_day_can_not_come_first(sign_in: SignIn):
    response = sign_in("sara").post(f"{REQUESTS}/check", json=dates("2027-02-03", "2027-02-01"))

    assert response.status_code == 422
    assert "end_date" in response.json()["error"]["fields"]


# Creating and submitting


def test_a_valid_request_waits_for_the_manager(
    session: Session, sign_in: SignIn, employee_id: FindId
):
    sara = sign_in("sara")
    details = {**dates("2027-02-01", "2027-02-03"), "note": "  Family visit "}
    created = sara.post(REQUESTS, json=details).json()

    assert created["status"] == "draft"
    assert reserved(sara) == 0

    sent = submit(sara, created["id"]).json()

    assert sent.pop("submitted_at").endswith("Z")
    assert sent == {
        "id": created["id"],
        "status": "pending_approval",
        "leave_type": "annual",
        "start_date": "2027-02-01",
        "end_date": "2027-02-03",
        "working_days": 3,
        "note": "Family visit",
        "requester": {"id": employee_id("sara"), "name": "Sara Khan"},
        "approver": {"id": employee_id("maya"), "name": "Maya Chen"},
        "replaces": None,
        "decision": None,
        "actions": ["withdraw", "change_dates"],
    }
    assert reserved(sara) == 3
    history = session.scalars(
        select(AuditRecord).filter_by(record_id=UUID(created["id"])).order_by(AuditRecord.at)
    ).all()
    assert [(r.action, r.result) for r in history] == [
        ("leave_request.create", AuditResult.ALLOWED),
        ("leave_request.submit", AuditResult.ALLOWED),
    ]
    assert all("Family" not in (r.reason or "") for r in history)


def test_a_request_that_breaks_a_rule_is_not_saved(session: Session, sign_in: SignIn):
    before = len(session.scalars(select(LeaveRequest)).all())

    response = sign_in("sara").post(REQUESTS, json=dates("2027-02-01", "2027-03-05"))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "insufficient_balance"
    assert "this request needs 24" in response.json()["error"]["message"]
    assert len(session.scalars(select(LeaveRequest)).all()) == before


@pytest.mark.parametrize("extra", [{"status": "approved"}, {"requester_id": str(uuid4())}])
def test_nobody_can_choose_the_status_or_the_requester(sign_in: SignIn, extra: dict):
    response = sign_in("sara").post(REQUESTS, json=dates("2027-02-01", "2027-02-03") | extra)

    assert response.status_code == 422


def test_the_rules_are_checked_again_when_sending(sign_in: SignIn, on):
    sara = sign_in("sara")
    first, same_dates = (draft(sara, "2027-02-01", "2027-02-03") for _ in range(2))
    submit(sara, first)

    refused = submit(sara, same_dates)

    assert refused.status_code == 422
    assert refused.json()["error"]["code"] == "overlapping_request"
    assert reserved(sara) == 3


def test_sending_twice_with_one_key_creates_one_request(sign_in: SignIn):
    sara = sign_in("sara")
    request_id = draft(sara, "2027-02-01", "2027-02-03")

    first, again = submit(sara, request_id, "key-1"), submit(sara, request_id, "key-1")

    assert again.status_code == 200
    assert again.json() == first.json()
    assert reserved(sara) == 3


def test_a_second_draft_with_the_same_key_returns_the_first_request(sign_in: SignIn):
    # The answer to the first try got lost, so the browser prepared and sent it all again.
    sara = sign_in("sara")
    first = submit(sara, draft(sara, "2027-02-01", "2027-02-03"), "key-1").json()
    copy = submit(sara, draft(sara, "2027-02-08", "2027-02-10"), "key-1")

    assert copy.json() == first
    assert reserved(sara) == 3


def test_two_people_can_use_the_same_key(sign_in: SignIn):
    for name in ("sara", "omar"):
        client = sign_in(name)
        response = submit(client, draft(client, "2027-02-01", "2027-02-03"), "key-1")
        assert response.json()["requester"]["name"].lower().startswith(name)


def test_a_sent_request_can_not_be_sent_again_with_another_key(sign_in: SignIn):
    sara = sign_in("sara")
    request_id = ask(sara, "2027-02-01", "2027-02-03")["id"]

    response = submit(sara, request_id)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_status_change"


def test_sending_needs_a_key(sign_in: SignIn):
    sara = sign_in("sara")

    response = sara.post(f"{REQUESTS}/{draft(sara, '2027-02-01', '2027-02-03')}/submit")

    assert response.status_code == 422


def test_two_requests_at_the_same_moment_can_not_book_the_same_days(
    sign_in: SignIn, monkeypatch: pytest.MonkeyPatch
):
    sara = sign_in("sara")
    drafts = [draft(sara, "2027-02-01", "2027-02-03") for _ in range(2)]
    # Holds each one just after its check, so both would pass if they could check together.
    both_checked = Barrier(2)
    choose = LeaveRules.approver_for

    def slowly(self: LeaveRules, requester: Employee):
        try:
            both_checked.wait(timeout=0.5)
        except Exception:  # noqa: BLE001 - the other one is waiting for its turn, as it should
            pass
        return choose(self, requester)

    monkeypatch.setattr(LeaveRules, "approver_for", slowly)

    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(lambda request_id: submit(sara, request_id), drafts))

    assert sorted(a.status_code for a in answers) == [200, 422]
    assert reserved(sara) == 3


# Choosing the approver


def test_the_backup_decides_while_the_manager_is_away(
    session: Session, sign_in: SignIn, book, employee_id: FindId
):
    daniel = Account(
        employee_id=UUID(employee_id("daniel")),
        email="daniel@example.com",
        role=Role.MANAGER,
        password_hash="x",
    )
    session.add(daniel)
    session.commit()
    book("maya", date(2027, 1, 4), date(2027, 1, 8), 5)

    assert ask(sign_in("sara"), "2027-02-01", "2027-02-03")["approver"]["name"] == "Daniel Okafor"


def test_a_manager_who_can_not_sign_in_is_skipped(sign_in: SignIn):
    # Hana reports to Elena, who has no account. Elena's backup is Maya.
    assert ask(sign_in("hana"), "2027-02-01", "2027-02-03")["approver"]["name"] == "Maya Chen"


@pytest.mark.parametrize("change", [{"active": False}, {"role": Role.EMPLOYEE}])
def test_an_account_that_can_not_decide_is_skipped(
    session: Session, sign_in: SignIn, change: dict[str, object]
):
    maya = session.scalars(select(Account).filter_by(email="maya@example.com")).one()
    for field, value in change.items():
        setattr(maya, field, value)
    session.commit()

    sent = ask(sign_in("sara"), "2027-02-01", "2027-02-03")

    # Maya's backup is Daniel, who has no account.
    assert (sent["status"], sent["approver"]) == ("submitted", None)


def test_nobody_becomes_their_own_approver(sign_in: SignIn):
    # Maya reports to Elena, who has no account, and Elena's backup is Maya herself.
    maya = sign_in("maya")

    sent = ask(maya, "2027-02-01", "2027-02-03")

    assert (sent["status"], sent["approver"]) == ("submitted", None)
    assert reserved(maya) == 3


# Reading


def test_you_see_your_own_requests_with_the_decision(sign_in: SignIn, employee_id: FindId):
    sara = sign_in("sara")
    draft(sara, "2027-02-01", "2027-02-03")

    items = sara.get(REQUESTS).json()["items"]

    # The latest first. The draft was never sent, so it isn't a request yet.
    assert [r["start_date"] for r in items] == ["2026-11-16", "2026-08-24", "2026-07-06"]
    assert items[0]["decision"] == {
        "decided_by": {"id": employee_id("maya"), "name": "Maya Chen"},
        "decided_at": "2026-06-15T15:00:00Z",
        "comment": None,
        "is_override": False,
    }


def test_who_can_open_a_request(session: Session, sign_in: SignIn):
    request_id = ask(sign_in("sara"), "2027-02-01", "2027-02-03")["id"]

    answers = {
        name: sign_in(name).get(f"{REQUESTS}/{request_id}").status_code
        for name in ("sara", "maya", "hana", "omar", "alex")
    }

    assert answers == {"sara": 200, "maya": 200, "hana": 200, "omar": 404, "alex": 404}
    denied = select(AuditRecord).filter_by(
        action="leave_request.read", result=AuditResult.DENIED, record_id=UUID(request_id)
    )
    assert len(session.scalars(denied).all()) == 2


def test_nobody_can_send_another_persons_draft(sign_in: SignIn):
    request_id = draft(sign_in("sara"), "2027-02-01", "2027-02-03")

    answers = [submit(sign_in(n), request_id).status_code for n in ("omar", "maya", "hana")]

    assert answers == [404, 404, 404]
    assert submit(sign_in("sara"), str(uuid4())).status_code == 404
