from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.errors import not_found
from app.models import Employee
from app.services.permissions import Action, Actor, Decision, Record, authorize, decide


@dataclass(frozen=True)
class Profile:
    id: UUID
    name: str
    job_title: str
    department: str
    manager_name: str | None
    phone: str | None
    address: str | None


def get_profile(session: Session, actor: Actor, employee_id: UUID) -> Profile:
    employee = session.get(Employee, employee_id)
    record = Record(
        "employee",
        id=employee_id,
        owner_id=employee.id if employee else None,
        manager_id=employee.manager_id if employee else None,
    )
    # Asked even when nobody has this ID, so a wrong guess looks the same and is audited too.
    authorize(session, actor, Action.PROFILE_READ, record)
    if employee is None:
        raise not_found()

    show_contact = decide(actor, Action.PROFILE_READ_CONTACT, record) is Decision.ALLOWED
    return Profile(
        id=employee.id,
        name=employee.name,
        job_title=employee.job_title,
        department=employee.department.name,
        manager_name=employee.manager.name if employee.manager else None,
        phone=employee.phone if show_contact else None,
        address=employee.address if show_contact else None,
    )
