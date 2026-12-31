from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, UtcDateTime, one_of
from app.models.people import Employee


class TicketCategory(StrEnum):
    POLICY = "policy"
    LEAVE = "leave"
    PAYROLL = "payroll"
    OTHER = "other"


class TicketStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class Ticket(HasId, Base):
    __tablename__ = "tickets"

    reference: Mapped[str] = mapped_column(String(20), unique=True)
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    category: Mapped[TicketCategory] = mapped_column(one_of(TicketCategory, "category"))
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[TicketStatus] = mapped_column(
        one_of(TicketStatus, "status"), default=TicketStatus.OPEN
    )
    reply: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))

    employee: Mapped[Employee] = relationship()
