"""Fill the database with a made-up company. Run it with `make db`.

Every record has a fixed ID, so running it again adds only what is missing and
never undoes a change someone made in the app.
"""

from datetime import UTC, date, datetime
from uuid import UUID, uuid5

from sqlalchemy.orm import Session

from app.database import Base, make_engine, migrate
from app.models import (
    Department,
    Employee,
    Holiday,
    LeaveAllowance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    PayrollSummary,
    Ticket,
    TicketCategory,
    TicketStatus,
)
from app.seeders.demo_logins import set_up_demo_logins
from app.seeders.policies import add_policies, split_policies
from app.settings import load_settings

NAMESPACE = UUID("6f1d3c1e-6a0b-4f0e-9a55-3f1f6f2b7c10")

# Name, job title, department, manager, backup approver, monthly pay in cents.
# Managers come before their reports, because each row points at an earlier one.
PEOPLE: list[tuple[str, str, str, str | None, str | None, int]] = [
    ("Elena Rossi", "Managing Director", "Leadership", None, "Maya Chen", 1_450_000),
    ("Maya Chen", "Engineering Manager", "Engineering", "Elena Rossi", "Daniel Okafor", 980_000),
    ("Daniel Okafor", "Support Manager", "Customer Support", "Elena Rossi", "Maya Chen", 860_000),
    ("Hana Sato", "HR Administrator", "Human Resources", "Elena Rossi", None, 720_000),
    ("Alex Morgan", "System Administrator", "IT", "Elena Rossi", None, 750_000),
    ("Sara Khan", "Software Engineer", "Engineering", "Maya Chen", None, 620_000),
    ("Omar Haddad", "Software Engineer", "Engineering", "Maya Chen", None, 640_000),
    ("Priya Nair", "Quality Engineer", "Engineering", "Maya Chen", None, 590_000),
    ("Liam Tremblay", "Support Specialist", "Customer Support", "Daniel Okafor", None, 480_000),
    ("Chloe Martin", "Support Specialist", "Customer Support", "Daniel Okafor", None, 470_000),
    ("Noah Kim", "Support Specialist", "Customer Support", "Daniel Okafor", None, 465_000),
    ("Grace Adeyemi", "Support Team Lead", "Customer Support", "Daniel Okafor", None, 560_000),
]

# Ontario public holidays. One that falls on a weekend is listed on the working day it moves to.
HOLIDAYS = {
    date(2026, 1, 1): "New Year's Day",
    date(2026, 2, 16): "Family Day",
    date(2026, 4, 3): "Good Friday",
    date(2026, 5, 18): "Victoria Day",
    date(2026, 7, 1): "Canada Day",
    date(2026, 9, 7): "Labour Day",
    date(2026, 10, 12): "Thanksgiving",
    date(2026, 12, 25): "Christmas Day",
    date(2026, 12, 28): "Boxing Day (observed)",
    date(2027, 1, 1): "New Year's Day",
    date(2027, 2, 15): "Family Day",
    date(2027, 3, 26): "Good Friday",
    date(2027, 5, 24): "Victoria Day",
    date(2027, 7, 1): "Canada Day",
    date(2027, 9, 6): "Labour Day",
    date(2027, 10, 11): "Thanksgiving",
    date(2027, 12, 27): "Christmas Day (observed)",
    date(2027, 12, 28): "Boxing Day (observed)",
}

# Requester, first day, last day, working days, status. The requester's manager decides.
LEAVE: list[tuple[str, date, date, int, LeaveStatus]] = [
    ("Sara Khan", date(2026, 7, 6), date(2026, 7, 17), 10, LeaveStatus.APPROVED),
    ("Sara Khan", date(2026, 8, 24), date(2026, 8, 28), 5, LeaveStatus.APPROVED),
    ("Sara Khan", date(2026, 11, 16), date(2026, 11, 17), 2, LeaveStatus.APPROVED),
    ("Omar Haddad", date(2027, 2, 8), date(2027, 2, 10), 3, LeaveStatus.PENDING_APPROVAL),
    ("Priya Nair", date(2027, 3, 22), date(2027, 3, 29), 5, LeaveStatus.APPROVED),
    ("Liam Tremblay", date(2027, 2, 16), date(2027, 2, 19), 4, LeaveStatus.REJECTED),
    ("Chloe Martin", date(2027, 1, 18), date(2027, 1, 22), 5, LeaveStatus.PENDING_APPROVAL),
]
CARRIED_DAYS = {"Sara Khan": 3}  # Everyone else used 15 days or fewer, so they carry the full 5.

PAY_DATES = {
    "2026-10": date(2026, 10, 30),
    "2026-11": date(2026, 11, 30),
    "2026-12": date(2026, 12, 31),
}

TICKETS = [
    ("HR-2026-0001", "Priya Nair", TicketCategory.OTHER, "How do I change my direct deposit?"),
    ("HR-2026-0002", "Noah Kim", TicketCategory.LEAVE, "Can I carry over more than 5 days?"),
]


def fixed_id(kind: str, key: str) -> UUID:
    return uuid5(NAMESPACE, f"{kind}:{key}")


def person_id(name: str) -> UUID:
    return fixed_id("employee", name)


def people() -> list[Base]:
    departments = dict.fromkeys(person[2] for person in PEOPLE)
    rows: list[Base] = [Department(id=fixed_id("department", d), name=d) for d in departments]
    for number, (name, job_title, department, manager, _, _) in enumerate(PEOPLE, start=1):
        rows.append(
            Employee(
                id=person_id(name),
                name=name,
                job_title=job_title,
                phone=f"416-555-01{number:02}",
                address=f"{number} Example Street, Toronto",
                department_id=fixed_id("department", department),
                manager_id=person_id(manager) if manager else None,
            )
        )
    return rows


def leave() -> list[Base]:
    rows: list[Base] = [Holiday(day=day, name=name) for day, name in HOLIDAYS.items()]
    for name, *_ in PEOPLE:
        for year in (2026, 2027):
            for leave_type, days in ((LeaveType.ANNUAL, 20), (LeaveType.SICK, 10)):
                carries = leave_type is LeaveType.ANNUAL and year == 2027
                rows.append(
                    LeaveAllowance(
                        id=fixed_id("allowance", f"{name}:{leave_type}:{year}"),
                        employee_id=person_id(name),
                        leave_type=leave_type,
                        year=year,
                        allowance_days=days,
                        carried_days=CARRIED_DAYS.get(name, 5) if carries else 0,
                    )
                )

    managers = {person[0]: person[3] for person in PEOPLE}
    for name, start, end, working_days, status in LEAVE:
        manager = managers[name]
        assert manager is not None
        decided = status in (LeaveStatus.APPROVED, LeaveStatus.REJECTED)
        # Asked for in the month before 2027 leave, or in June for 2026 leave.
        asked = datetime(2026, 12 if start.year == 2027 else 6, 14, 15, 0, tzinfo=UTC)
        rows.append(
            LeaveRequest(
                id=fixed_id("leave", f"{name}:{start}"),
                requester_id=person_id(name),
                approver_id=person_id(manager),
                leave_type=LeaveType.ANNUAL,
                start_date=start,
                end_date=end,
                working_days=working_days,
                status=status,
                created_at=asked,
                submitted_at=asked,
                decided_by_id=person_id(manager) if decided else None,
                decided_at=asked.replace(day=15) if decided else None,
                decision_comment="Two others are already away that week."
                if status is LeaveStatus.REJECTED
                else None,
            )
        )
    return rows


def payroll() -> list[Base]:
    rows: list[Base] = []
    for number, (name, *_, gross) in enumerate(PEOPLE, start=1):
        deductions = gross * 24 // 100
        for period, pay_date in PAY_DATES.items():
            rows.append(
                PayrollSummary(
                    id=fixed_id("payroll", f"{name}:{period}"),
                    employee_id=person_id(name),
                    period=period,
                    gross_cents=gross,
                    deductions_cents=deductions,
                    net_cents=gross - deductions,
                    pay_date=pay_date,
                    bank_account_last4=f"{4000 + number * 137}",
                )
            )
    return rows


def tickets() -> list[Base]:
    return [
        Ticket(
            id=fixed_id("ticket", reference),
            reference=reference,
            employee_id=person_id(name),
            category=category,
            summary=summary,
            status=TicketStatus.OPEN,
            created_at=datetime(2026, 12, 14, 15, 0, tzinfo=UTC),
        )
        for reference, name, category, summary in TICKETS
    ]


def add_missing(session: Session, rows: list[Base]) -> int:
    added = 0
    for row in rows:
        key = row.day if isinstance(row, Holiday) else row.id
        if session.get(type(row), key) is None:
            session.add(row)
            session.flush()  # Now, so the next row can point at this one.
            added += 1
    return added


def seed(session: Session) -> int:
    added = add_missing(session, people())
    if added:
        # Backups can point at someone further down the list, so they are set at the end.
        for name, _, _, _, backup, _ in PEOPLE:
            employee = session.get(Employee, person_id(name))
            if backup and employee and employee.backup_approver_id is None:
                employee.backup_approver_id = person_id(backup)
    added += add_missing(session, [*leave(), *payroll(), *tickets()])
    session.commit()
    return added


if __name__ == "__main__":
    settings = load_settings()
    migrate(settings.database_url)
    engine = make_engine(settings.database_url, settings.database_busy_timeout_ms)
    with Session(engine) as session:
        print(f"Database ready. Added {seed(session)} records.")
        print(f"Added {add_policies(session)} policies from policies/.")
        split_policies(session)
        set_up_demo_logins(session)
        print("Demo sign-in details are in README.md.")
