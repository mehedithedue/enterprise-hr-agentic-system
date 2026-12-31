from datetime import timedelta

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models import Employee, Holiday, LeaveAllowance, LeaveRequest, LeaveStatus, LeaveType
from app.seeders.company import seed


def everything(session: Session) -> dict[str, list[tuple[object, ...]]]:
    return {
        table.name: sorted((tuple(row) for row in session.execute(select(table))), key=repr)
        for table in Base.metadata.sorted_tables
    }


def test_the_company_has_enough_people_to_test_every_role(session: Session):
    seed(session)

    people = session.scalars(select(Employee)).all()
    managers = {person.manager_id for person in people if person.manager_id}
    titles = [person.job_title for person in people]

    assert len(people) == 12
    assert len(managers) == 3
    assert titles.count("HR Administrator") == 1
    assert titles.count("System Administrator") == 1


def test_seeding_twice_gives_the_same_data(session: Session):
    seed(session)
    first = everything(session)

    seed(session)

    assert everything(session) == first


def test_seeding_again_keeps_changes_people_made(session: Session):
    seed(session)
    sara = session.scalars(select(Employee).where(Employee.name == "Sara Khan")).one()
    sara.phone = "416-555-0199"
    session.commit()

    seed(session)

    session.refresh(sara)
    assert sara.phone == "416-555-0199"


def test_leave_days_skip_weekends_and_holidays(session: Session):
    seed(session)
    holidays = set(session.scalars(select(Holiday.day)))

    for request in session.scalars(select(LeaveRequest)):
        length = (request.end_date - request.start_date).days + 1
        days = [request.start_date + timedelta(days=n) for n in range(length)]
        working = [day for day in days if day.weekday() < 5 and day not in holidays]
        assert request.working_days == len(working), request.start_date


def test_holidays_fall_on_working_days(session: Session):
    seed(session)

    assert all(day.weekday() < 5 for day in session.scalars(select(Holiday.day)))


def test_carried_days_match_what_was_left_last_year(session: Session):
    seed(session)
    annual = select(LeaveAllowance).where(LeaveAllowance.leave_type == LeaveType.ANNUAL)
    last_year = {a.employee_id: a for a in session.scalars(annual.filter_by(year=2026))}

    for allowance in session.scalars(annual.filter_by(year=2027)):
        used = session.scalar(
            select(func.coalesce(func.sum(LeaveRequest.working_days), 0)).where(
                LeaveRequest.requester_id == allowance.employee_id,
                LeaveRequest.leave_type == LeaveType.ANNUAL,
                LeaveRequest.status == LeaveStatus.APPROVED,
                extract("year", LeaveRequest.start_date) == 2026,
            )
        )
        left = last_year[allowance.employee_id].allowance_days - used
        assert allowance.carried_days == min(5, left)
