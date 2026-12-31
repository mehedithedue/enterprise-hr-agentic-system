import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult
from tests.conftest import SignIn

CONTACT = "/api/me/contact"


def audited(session: Session) -> list[AuditRecord]:
    return list(session.scalars(select(AuditRecord).filter_by(action="profile.update_contact")))


def test_sara_changes_her_phone_and_nothing_else(sign_in: SignIn):
    sara, omar = sign_in("sara"), sign_in("omar")
    before, omars = sara.get("/api/me/profile").json(), omar.get("/api/me/profile").json()

    changed = sara.patch(CONTACT, json={"phone": "  +1 (416) 555-0199 "})

    assert changed.status_code == 200
    assert changed.json() == before | {"phone": "+1 (416) 555-0199"}
    assert sara.get("/api/me/profile").json() == changed.json()
    assert omar.get("/api/me/profile").json() == omars


def test_the_history_says_which_fields_changed_but_not_the_new_values(
    session: Session, sign_in: SignIn
):
    sara = sign_in("sara")

    sara.patch(CONTACT, json={"phone": "416-555-0199", "address": "1 New Street, Toronto"})
    sara.patch(CONTACT, json={"phone": "416-555-0199"})  # The same again changes nothing

    records = audited(session)
    assert [(r.result, r.reason) for r in records] == [(AuditResult.ALLOWED, "phone, address")]


@pytest.mark.parametrize(
    "field", ["name", "job_title", "manager_id", "role", "salary", "employee_id"]
)
def test_any_other_field_is_refused(session: Session, sign_in: SignIn, field: str):
    sara = sign_in("sara")
    before = sara.get("/api/me/profile").json()

    response = sara.patch(CONTACT, json={"phone": "416-555-0199", field: "something"})

    assert response.status_code == 422
    assert field in response.json()["error"]["fields"]
    assert sara.get("/api/me/profile").json() == before
    assert audited(session) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("phone", "  "),
        ("phone", "call me"),
        ("phone", "12345"),
        ("phone", "4" * 51),
        ("address", "  "),
        ("address", "x" * 501),
    ],
)
def test_a_value_we_cannot_use_is_explained_next_to_its_field(
    sign_in: SignIn, field: str, value: str
):
    sara = sign_in("sara")
    before = sara.get("/api/me/profile").json()

    response = sara.patch(CONTACT, json={field: value})

    assert response.status_code == 422
    assert list(response.json()["error"]["fields"]) == [field]
    assert sara.get("/api/me/profile").json() == before
