from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult
from tests.conftest import SignIn

FindId = Callable[[str], str]


def account(admin: TestClient, email: str) -> dict[str, object]:
    return next(a for a in admin.get("/api/accounts").json()["items"] if a["email"] == email)


def audited(session: Session, action: str) -> list[AuditRecord]:
    return list(session.scalars(select(AuditRecord).filter_by(action=action)))


@pytest.mark.parametrize("name", ["sara", "maya", "hana"])
def test_only_a_system_administrator_opens_accounts(session: Session, sign_in: SignIn, name: str):
    response = sign_in(name).get("/api/accounts")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"
    assert audited(session, "account.manage")[0].result is AuditResult.DENIED


def test_the_list_shows_everyone_and_marks_your_own(sign_in: SignIn):
    accounts = sign_in("alex").get("/api/accounts").json()["items"]

    assert [a["name"] for a in accounts] == sorted(a["name"] for a in accounts)
    assert len(accounts) == 5
    assert [a["email"] for a in accounts if not a["can_change"]] == ["alex@example.com"]
    assert "password_hash" not in accounts[0]


def test_a_new_account_starts_with_a_temporary_password(
    session: Session, sign_in: SignIn, visitor: TestClient, employee_id: FindId
):
    alex = sign_in("alex")
    created = alex.post(
        "/api/accounts",
        json={
            "employee_id": employee_id("priya"),
            "email": "Priya@example.com",
            "role": "employee",
        },
    )

    assert created.status_code == 201
    password = created.json()["temporary_password"]
    signed_in = visitor.post(
        "/api/auth/sign-in", json={"email": "priya@example.com", "password": password}
    )
    assert signed_in.json()["must_change_password"] is True
    assert password not in (audited(session, "account.create")[0].reason or "")
    names = [c["name"] for c in alex.get("/api/accounts/candidates").json()["items"]]
    assert "Priya Nair" not in names
    assert "Liam Tremblay" in names


def test_one_account_per_person_and_per_email(sign_in: SignIn, employee_id: FindId):
    alex = sign_in("alex")

    def create(name: str, email: str) -> tuple[int, str]:
        body = {"employee_id": employee_id(name), "email": email, "role": "employee"}
        response = alex.post("/api/accounts", json=body)
        return response.status_code, response.json()["error"]["code"]

    assert create("sara", "sara.khan@example.com") == (409, "account_exists")
    assert create("priya", "sara@example.com") == (409, "email_taken")


def test_a_role_change_works_at_once(session: Session, sign_in: SignIn, employee_id: FindId):
    alex, sara = sign_in("alex"), sign_in("sara")
    liam = f"/api/employees/{employee_id('liam')}/profile"
    assert sara.get(liam).status_code == 404

    url = f"/api/accounts/{account(alex, 'sara@example.com')['id']}"
    changed = alex.patch(url, json={"role": "hr_admin"})

    assert changed.json()["role"] == "hr_admin"
    assert sara.get(liam).status_code == 200
    assert audited(session, "account.change_role")[0].reason == "employee to hr_admin"


def test_turning_an_account_off_signs_the_person_out(
    sign_in: SignIn, visitor: TestClient, logins: dict[str, str]
):
    alex, sara = sign_in("alex"), sign_in("sara")
    url = f"/api/accounts/{account(alex, 'sara@example.com')['id']}"

    assert alex.patch(url, json={"active": False}).json()["active"] is False

    assert sara.get("/api/auth/me").status_code == 401
    login = {"email": "sara@example.com", "password": logins["sara@example.com"]}
    assert visitor.post("/api/auth/sign-in", json=login).status_code == 401
    alex.patch(url, json={"active": True})
    assert visitor.post("/api/auth/sign-in", json=login).status_code == 200


def test_resetting_a_password_replaces_the_old_one(
    sign_in: SignIn, visitor: TestClient, logins: dict[str, str]
):
    alex, sara = sign_in("alex"), sign_in("sara")
    url = f"/api/accounts/{account(alex, 'sara@example.com')['id']}/reset-password"

    password = alex.post(url).json()["temporary_password"]

    assert sara.get("/api/auth/me").status_code == 401
    old = {"email": "sara@example.com", "password": logins["sara@example.com"]}
    assert visitor.post("/api/auth/sign-in", json=old).status_code == 401
    new = visitor.post("/api/auth/sign-in", json=old | {"password": password})
    assert new.json()["must_change_password"] is True


def test_an_administrator_cannot_change_their_own_account(session: Session, sign_in: SignIn):
    alex = sign_in("alex")
    url = f"/api/accounts/{account(alex, 'alex@example.com')['id']}"

    assert alex.patch(url, json={"role": "hr_admin"}).status_code == 403
    assert alex.patch(url, json={"active": False}).status_code == 403
    assert alex.post(f"{url}/reset-password").status_code == 403
    assert account(alex, "alex@example.com")["role"] == "system_admin"
    assert len(audited(session, "account.manage")) == 3


def test_a_field_we_do_not_know_is_refused(sign_in: SignIn):
    alex = sign_in("alex")
    url = f"/api/accounts/{account(alex, 'sara@example.com')['id']}"

    response = alex.patch(url, json={"role": "manager", "employee_id": "someone-else"})

    assert response.status_code == 422
    assert account(alex, "sara@example.com")["role"] == "employee"
