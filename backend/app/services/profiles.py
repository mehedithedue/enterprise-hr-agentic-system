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


class ProfileService:
    """Everything here is done as `actor`. No method takes the current user, so no caller can
    act as someone else."""

    def __init__(self, session: Session, actor: Actor) -> None:
        self._session = session
        self._actor = actor

    def get_own_profile(self) -> Profile:
        return self.get_profile(self._actor.employee_id)

    def get_profile(self, employee_id: UUID) -> Profile:
        employee = self._session.get(Employee, employee_id)
        record = Record(
            "employee",
            id=employee_id,
            owner_id=employee.id if employee else None,
            manager_id=employee.manager_id if employee else None,
        )
        # Asked even when nobody has this ID, so a wrong guess looks the same and is audited too.
        authorize(self._session, self._actor, Action.PROFILE_READ, record)
        if employee is None:
            raise not_found()

        contact = decide(self._actor, Action.PROFILE_READ_CONTACT, record)
        show_contact = contact is Decision.ALLOWED
        return Profile(
            id=employee.id,
            name=employee.name,
            job_title=employee.job_title,
            department=employee.department.name,
            manager_name=employee.manager.name if employee.manager else None,
            phone=employee.phone if show_contact else None,
            address=employee.address if show_contact else None,
        )
