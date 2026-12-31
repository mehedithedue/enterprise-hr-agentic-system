"""Sign-in details for trying the app. `make db` sets them up, and the README shows them."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, Employee, Role
from app.services import passwords
from app.services.sign_in import end_sessions

# Public on purpose: every person and record here is made up. Real accounts never use it,
# because the administrator's screen gives each one a random temporary password.
DEMO_PASSWORD = "hr-demo-2026"

DEMO = [
    ("Sara Khan", Role.EMPLOYEE),
    ("Omar Haddad", Role.EMPLOYEE),
    ("Maya Chen", Role.MANAGER),
    ("Hana Sato", Role.HR_ADMIN),
    ("Alex Morgan", Role.SYSTEM_ADMIN),
]


def demo_email(name: str) -> str:
    return f"{name.split()[0].lower()}@example.com"


def set_up_demo_logins(session: Session) -> dict[str, str]:
    """Makes the README's sign-in details work, and returns each password by email."""
    for name, role in DEMO:
        email = demo_email(name)
        account = session.scalars(select(Account).where(Account.email == email)).one_or_none()
        if account is None:
            employee = session.scalars(select(Employee).where(Employee.name == name)).one()
            account = Account(employee_id=employee.id, email=email, role=role)
            session.add(account)
        elif passwords.matches(DEMO_PASSWORD, account.password_hash):
            continue
        else:
            end_sessions(session, account)
        account.password_hash = passwords.hash_password(DEMO_PASSWORD)
        account.must_change_password = False
    session.commit()
    return {demo_email(name): DEMO_PASSWORD for name, _ in DEMO}
