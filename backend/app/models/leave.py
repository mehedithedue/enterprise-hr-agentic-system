from datetime import UTC, date, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, UtcDateTime, one_of
from app.models.people import Employee


class LeaveType(StrEnum):
    ANNUAL = "annual"
    SICK = "sick"
    UNPAID = "unpaid"


class LeaveStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class Holiday(Base):
    __tablename__ = "holidays"

    day: Mapped[date] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))


class LeaveAllowance(HasId, Base):
    """The days a person starts the year with. Used and reserved days come from requests."""

    __tablename__ = "leave_allowances"
    __table_args__ = (
        UniqueConstraint("employee_id", "leave_type", "year"),
        CheckConstraint("allowance_days >= 0 AND carried_days >= 0", name="days_not_negative"),
    )

    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"))
    leave_type: Mapped[LeaveType] = mapped_column(one_of(LeaveType, "leave_type"))
    year: Mapped[int]
    allowance_days: Mapped[int]
    carried_days: Mapped[int] = mapped_column(default=0)


class LeaveRequest(HasId, Base):
    __tablename__ = "leave_requests"
    # The services check these rules too. Here they hold even if a service has a bug.
    __table_args__ = (
        UniqueConstraint("requester_id", "idempotency_key"),
        CheckConstraint("end_date >= start_date", name="ends_after_it_starts"),
        CheckConstraint("working_days > 0", name="has_working_days"),
        CheckConstraint("approver_id != requester_id", name="approver_is_someone_else"),
        CheckConstraint("decided_by_id != requester_id", name="decider_is_someone_else"),
        CheckConstraint("replaces_id != id", name="replaces_another_request"),
        CheckConstraint(
            "status NOT IN ('approved', 'rejected') "
            "OR (decided_by_id IS NOT NULL AND decided_at IS NOT NULL)",
            name="outcome_has_a_decider",
        ),
    )

    requester_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    approver_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), index=True)
    leave_type: Mapped[LeaveType] = mapped_column(one_of(LeaveType, "leave_type"))
    start_date: Mapped[date]
    end_date: Mapped[date]
    working_days: Mapped[int]
    note: Mapped[str | None] = mapped_column(Text)
    status: Mapped[LeaveStatus] = mapped_column(
        one_of(LeaveStatus, "status"), default=LeaveStatus.DRAFT
    )
    # Set when this request changes the dates of an earlier one.
    replaces_id: Mapped[UUID | None] = mapped_column(ForeignKey("leave_requests.id"))
    idempotency_key: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))
    submitted_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    decided_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"))
    decided_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    decision_comment: Mapped[str | None] = mapped_column(Text)
    is_override: Mapped[bool] = mapped_column(default=False)

    requester: Mapped[Employee] = relationship(foreign_keys=[requester_id])
    approver: Mapped[Employee | None] = relationship(foreign_keys=[approver_id])
    decided_by: Mapped[Employee | None] = relationship(foreign_keys=[decided_by_id])
    replaces: Mapped["LeaveRequest | None"] = relationship(remote_side="LeaveRequest.id")
