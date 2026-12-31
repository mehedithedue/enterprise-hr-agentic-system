import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.errors import invalid
from app.models import AuditResult, Employee
from app.services import audit
from app.services.employees import authorized_employee, employee_record
from app.services.permissions import Action, Actor, Decision, decide

PHONE_LENGTH = 50
ADDRESS_LENGTH = 500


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
        return self._profile(
            authorized_employee(self._session, self._actor, Action.PROFILE_READ, employee_id)
        )

    def update_own_contact(self, phone: str | None = None, address: str | None = None) -> Profile:
        """Changes only what is given. There is no way to name another person or field."""
        employee = authorized_employee(
            self._session, self._actor, Action.PROFILE_UPDATE_CONTACT, self._actor.employee_id
        )
        new = _clean_contact(phone, address)
        changed = [field for field, value in new.items() if getattr(employee, field) != value]
        for field in changed:
            setattr(employee, field, new[field])
        if changed:
            audit.add(
                self._session,
                Action.PROFILE_UPDATE_CONTACT,
                AuditResult.ALLOWED,
                actor_id=self._actor.employee_id,
                record_type="employee",
                record_id=employee.id,
                # Only the names: the history can't be deleted, so private values stay out of it.
                reason=", ".join(changed),
            )
        self._session.commit()
        return self._profile(employee)

    def _profile(self, employee: Employee) -> Profile:
        contact = decide(self._actor, Action.PROFILE_READ_CONTACT, employee_record(employee))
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


def _clean_contact(phone: str | None, address: str | None) -> dict[str, str]:
    new: dict[str, str] = {}
    problems: dict[str, str] = {}
    if phone is not None:
        new["phone"] = phone.strip()
        digits = re.sub(r"\D", "", new["phone"])
        if not re.fullmatch(r"[0-9 +().x-]+", new["phone"]) or len(digits) < 7:
            problems["phone"] = "Enter a phone number, such as 416-555-0100."
        elif len(new["phone"]) > PHONE_LENGTH:
            problems["phone"] = f"Use at most {PHONE_LENGTH} characters."
    if address is not None:
        new["address"] = address.strip()
        if not new["address"]:
            problems["address"] = "Enter your address."
        elif len(new["address"]) > ADDRESS_LENGTH:
            problems["address"] = f"Use at most {ADDRESS_LENGTH} characters."
    if problems:
        raise invalid(problems)
    return new
