from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Account, AuditRecord, AuditResult, SignInSession
from tests.conftest import SignIn

OPEN_ROUTES = {"/api/health", "/api/auth/sign-in"}
SARA = "sara@example.com"
NEW_PASSWORD = "a much better password"


def error_code(response) -> str:
    return response.json()["error"]["code"]


def test_every_other_route_needs_a_session(app: FastAPI, visitor: TestClient):
    routes = {
        (method, path)
        for path, methods in app.openapi()["paths"].items()
        for method in methods
        if path not in OPEN_ROUTES
    }

    assert ("get", "/api/accounts") in routes
    for method, path in routes:
        response = visitor.request(method, path)
        assert (response.status_code, error_code(response)) == (401, "not_signed_in"), path


def test_signing_in_shows_who_you_are(sign_in: SignIn):
    me = sign_in("sara").get("/api/auth/me").json()

    assert (me["name"], me["email"], me["role"]) == ("Sara Khan", SARA, "employee")
    assert "profile.read" in me["permissions"]
    assert "account.manage" not in me["permissions"]


def test_the_email_can_be_typed_in_capitals(visitor: TestClient, logins: dict[str, str]):
    response = visitor.post(
        "/api/auth/sign-in", json={"email": " SARA@Example.com ", "password": logins[SARA]}
    )

    assert response.status_code == 200


def test_scripts_cannot_read_the_cookie(visitor: TestClient, logins: dict[str, str]):
    response = visitor.post("/api/auth/sign-in", json={"email": SARA, "password": logins[SARA]})
    cookie = response.headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=lax" in cookie


def test_the_database_never_holds_the_cookie_value(session: Session, sign_in: SignIn):
    cookie = sign_in("sara").cookies["session"]

    assert cookie not in session.scalars(select(SignInSession.token_hash)).all()


def test_a_wrong_email_and_a_wrong_password_look_the_same(visitor: TestClient):
    wrong_password = visitor.post("/api/auth/sign-in", json={"email": SARA, "password": "nope"})
    wrong_email = visitor.post(
        "/api/auth/sign-in", json={"email": "nobody@example.com", "password": "nope"}
    )

    assert wrong_password.status_code == wrong_email.status_code == 401
    assert wrong_password.json() == wrong_email.json()
    assert error_code(wrong_email) == "wrong_credentials"


def test_five_wrong_passwords_make_that_email_wait(visitor: TestClient, logins: dict[str, str]):
    for _ in range(5):
        visitor.post("/api/auth/sign-in", json={"email": SARA, "password": "nope"})

    sara = visitor.post("/api/auth/sign-in", json={"email": SARA, "password": logins[SARA]})
    omar = "omar@example.com"
    other = visitor.post("/api/auth/sign-in", json={"email": omar, "password": logins[omar]})

    assert (sara.status_code, error_code(sara)) == (429, "too_many_attempts")
    assert other.status_code == 200


def test_signing_out_ends_the_session_on_the_server(sign_in: SignIn, visitor: TestClient):
    sara = sign_in("sara")
    cookie = sara.cookies["session"]

    assert sara.post("/api/auth/sign-out").status_code == 204

    visitor.cookies.set("session", cookie)
    assert visitor.get("/api/auth/me").status_code == 401


def test_an_old_session_stops_working(session: Session, sign_in: SignIn):
    sara = sign_in("sara")
    session.execute(
        update(SignInSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    session.commit()

    assert sara.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize(
    "headers",
    [{"Sec-Fetch-Site": "cross-site"}, {"Origin": "https://evil.example"}],
)
def test_another_website_cannot_make_changes(sign_in: SignIn, headers: dict[str, str]):
    response = sign_in("sara").post("/api/auth/sign-out", headers=headers)

    assert (response.status_code, error_code(response)) == (403, "wrong_origin")


def test_changing_the_password(sign_in: SignIn, visitor: TestClient, logins: dict[str, str]):
    sara, other_browser = sign_in("sara"), sign_in("sara")

    changed = sara.post(
        "/api/auth/change-password",
        json={"current_password": logins[SARA], "new_password": NEW_PASSWORD},
    )

    assert changed.status_code == 204
    assert sara.get("/api/auth/me").status_code == 200
    assert other_browser.get("/api/auth/me").status_code == 401
    old = visitor.post("/api/auth/sign-in", json={"email": SARA, "password": logins[SARA]})
    new = visitor.post("/api/auth/sign-in", json={"email": SARA, "password": NEW_PASSWORD})
    assert (old.status_code, new.status_code) == (401, 200)


@pytest.mark.parametrize(
    ("current", "new", "field"),
    [
        ("wrong", NEW_PASSWORD, "current_password"),
        (None, "too short", "new_password"),
        (None, None, "new_password"),  # the same password again
    ],
)
def test_a_bad_password_change_names_the_field(
    sign_in: SignIn, logins: dict[str, str], current: str | None, new: str | None, field: str
):
    response = sign_in("sara").post(
        "/api/auth/change-password",
        json={"current_password": current or logins[SARA], "new_password": new or logins[SARA]},
    )

    assert response.status_code == 422
    assert list(response.json()["error"]["fields"]) == [field]


def test_a_temporary_password_must_be_changed_first(session: Session, sign_in: SignIn):
    session.execute(update(Account).where(Account.email == SARA).values(must_change_password=True))
    session.commit()
    sara = sign_in("sara")

    assert sara.get("/api/auth/me").json()["must_change_password"] is True
    refused = sara.get("/api/me/profile")
    assert (refused.status_code, error_code(refused)) == (403, "password_change_required")


def test_a_password_is_never_sent_back_in_an_error(visitor: TestClient):
    response = visitor.post(
        "/api/auth/sign-in", json={"email": SARA, "password": {"typed": "my-secret"}}
    )

    assert error_code(response) == "invalid_input"
    assert "my-secret" not in response.text


def test_good_and_bad_sign_ins_are_both_audited(
    session: Session, sign_in: SignIn, visitor: TestClient
):
    sign_in("sara")
    visitor.post("/api/auth/sign-in", json={"email": SARA, "password": "nope"})

    records = session.scalars(select(AuditRecord).order_by(AuditRecord.at)).all()
    assert [(r.action, r.result) for r in records] == [
        ("sign_in", AuditResult.ALLOWED),
        ("sign_in", AuditResult.DENIED),
    ]
    assert records[1].actor_id is None
    assert "nope" not in (records[1].reason or "")
