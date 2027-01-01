from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, UtcDateTime, one_of
from app.models.people import Employee


class AuditResult(StrEnum):
    ALLOWED = "allowed"
    DENIED = "denied"
    FAILED = "failed"


class AuditRecord(HasId, Base):
    __tablename__ = "audit_records"

    at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC), index=True)
    # Empty when nobody is signed in, such as a failed sign-in.
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), index=True)
    action: Mapped[str] = mapped_column(String(100))
    record_type: Mapped[str] = mapped_column(String(50))
    # Not a foreign key: a denied attempt may name a record that doesn't exist.
    record_id: Mapped[UUID | None]
    result: Mapped[AuditResult] = mapped_column(one_of(AuditResult, "result"))
    reason: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[Employee | None] = relationship()


@event.listens_for(AuditRecord, "before_update")
@event.listens_for(AuditRecord, "before_delete")
def _refuse(*_: object) -> None:
    raise RuntimeError("Audit records are never changed or deleted")
