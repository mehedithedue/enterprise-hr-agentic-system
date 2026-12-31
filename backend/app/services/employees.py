from uuid import UUID

from sqlalchemy.orm import Session

from app.errors import not_found
from app.models import Employee
from app.services.permissions import Action, Actor, Record, authorize


def employee_record(employee: Employee) -> Record:
    return Record("employee", id=employee.id, owner_id=employee.id, manager_id=employee.manager_id)


def authorized_employee(
    session: Session, actor: Actor, action: Action, employee_id: UUID
) -> Employee:
    employee = session.get(Employee, employee_id)
    # Asked even when nobody has this ID, so a wrong guess looks the same and is audited too.
    record = employee_record(employee) if employee else Record("employee", id=employee_id)
    authorize(session, actor, action, record)
    if employee is None:
        raise not_found()
    return employee
