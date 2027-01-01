from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, HasId, UtcDateTime


class Notification(HasId, Base):
    """Tells one person that something happened to a leave request."""

    __tablename__ = "notifications"

    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))
    read: Mapped[bool] = mapped_column(default=False)
