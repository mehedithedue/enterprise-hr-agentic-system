from datetime import UTC, date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import (
    AuditRecord,
    AuditResult,
    Department,
    Employee,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    PayrollSummary,
    Policy,
)


def add_employee(session: Session, name: str = "Sara Khan") -> Employee:
    employee = Employee(
        name=name,
        job_title="Engineer",
        department=Department(name=f"Department of {name}"),
        phone="416-555-0100",
        address="1 Example Street, Toronto",
    )
    session.add(employee)
    session.commit()
    return employee


def leave_request(requester: Employee, **changes: object) -> LeaveRequest:
    values: dict[str, object] = {
        "requester_id": requester.id,
        "leave_type": LeaveType.ANNUAL,
        "start_date": date(2027, 1, 4),
        "end_date": date(2027, 1, 6),
        "working_days": 3,
    }
    return LeaveRequest(**(values | changes))


def test_migrations_build_exactly_what_the_models_describe(engine: Engine):
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)

    assert differences == []


def test_a_reference_to_a_missing_record_is_refused(session: Session):
    session.add(
        Employee(
            name="Nobody",
            job_title="None",
            department_id=uuid4(),
            phone="416-555-0100",
            address="1 Example Street, Toronto",
        )
    )

    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        session.commit()


def test_readers_and_a_writer_can_work_at_the_same_time(engine: Engine):
    with engine.connect() as connection:
        assert connection.scalar(text("PRAGMA journal_mode")) == "wal"
        assert connection.scalar(text("PRAGMA busy_timeout")) == 5000


def test_a_new_leave_request_is_a_draft(session: Session):
    request = leave_request(add_employee(session))
    session.add(request)
    session.commit()

    assert request.status is LeaveStatus.DRAFT


def test_nobody_can_be_their_own_approver(session: Session):
    sara = add_employee(session)
    session.add(leave_request(sara, approver_id=sara.id))

    with pytest.raises(IntegrityError, match="approver_is_someone_else"):
        session.commit()


def test_approved_leave_must_name_who_decided(session: Session):
    sara = add_employee(session)
    session.add(leave_request(sara, status=LeaveStatus.APPROVED))

    with pytest.raises(IntegrityError, match="outcome_has_a_decider"):
        session.commit()


def test_nobody_can_decide_their_own_request(session: Session):
    sara = add_employee(session)
    session.add(
        leave_request(
            sara,
            status=LeaveStatus.APPROVED,
            decided_by_id=sara.id,
            decided_at=datetime.now(UTC),
        )
    )

    with pytest.raises(IntegrityError, match="decider_is_someone_else"):
        session.commit()


def test_leave_cannot_end_before_it_starts(session: Session):
    sara = add_employee(session)
    session.add(leave_request(sara, end_date=date(2027, 1, 1)))

    with pytest.raises(IntegrityError, match="ends_after_it_starts"):
        session.commit()


def test_payroll_that_does_not_add_up_is_refused(session: Session):
    session.add(
        PayrollSummary(
            employee_id=add_employee(session).id,
            period="2026-12",
            gross_cents=620_000,
            deductions_cents=148_000,
            net_cents=999_999,
            pay_date=date(2026, 12, 31),
            bank_account_last4="4821",
        )
    )

    with pytest.raises(IntegrityError, match="net_adds_up"):
        session.commit()


def test_a_policy_without_readers_is_refused(session: Session):
    session.add(
        Policy(
            title="Annual leave", category="leave", version="1.0", effective_date=date(2027, 1, 1)
        )
    )

    with pytest.raises(IntegrityError, match="policies.readers"):
        session.commit()


def test_times_are_stored_in_utc(session: Session):
    toronto = timezone(timedelta(hours=-5))
    record = AuditRecord(
        at=datetime(2026, 12, 30, 9, 5, tzinfo=toronto),
        action="leave_request.create",
        record_type="leave_request",
        result=AuditResult.ALLOWED,
    )
    session.add(record)
    session.commit()
    session.expire_all()

    assert record.at == datetime(2026, 12, 30, 14, 5, tzinfo=UTC)
    assert record.at.tzinfo is UTC


def test_a_time_without_a_timezone_is_refused(session: Session):
    session.add(
        AuditRecord(
            at=datetime(2026, 12, 30, 9, 5),
            action="leave_request.create",
            record_type="leave_request",
            result=AuditResult.ALLOWED,
        )
    )

    with pytest.raises(StatementError, match="timezone"):
        session.commit()
