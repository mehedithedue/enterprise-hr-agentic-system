import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account
from app.seeders.demo_logins import DEMO_PASSWORD, set_up_demo_logins
from app.services import passwords
from app.settings import BACKEND


@pytest.mark.parametrize("file", ["README.md", "frontend/src/features/auth/DemoLogins.tsx"])
def test_every_demo_login_is_shown(logins: dict[str, str], file: str):
    shown = (BACKEND.parent / file).read_text()

    assert {email.split("@")[0] for email in logins} == {"sara", "omar", "maya", "hana", "alex"}
    assert [email for email in logins if email not in shown] == []
    assert DEMO_PASSWORD in shown


def test_running_it_again_keeps_people_signed_in(session: Session, sign_in):
    sara = sign_in("sara")

    set_up_demo_logins(session)

    assert sara.get("/api/auth/me").status_code == 200


def test_running_it_again_puts_a_changed_password_back(session: Session, sign_in):
    old_browser = sign_in("sara")
    account = session.scalars(select(Account).where(Account.email == "sara@example.com")).one()
    account.password_hash = passwords.hash_password("something else entirely")
    account.must_change_password = True
    session.commit()

    set_up_demo_logins(session)

    assert old_browser.get("/api/auth/me").status_code == 401
    assert sign_in("sara").get("/api/auth/me").json()["must_change_password"] is False
