from datetime import date
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, HasId


class PayrollSummary(HasId, Base):
    __tablename__ = "payroll_summaries"
    __table_args__ = (
        UniqueConstraint("employee_id", "period"),
        CheckConstraint("net_cents = gross_cents - deductions_cents", name="net_adds_up"),
    )

    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"))
    period: Mapped[str] = mapped_column(String(7))
    gross_cents: Mapped[int]
    deductions_cents: Mapped[int]
    net_cents: Mapped[int]
    currency: Mapped[str] = mapped_column(String(3), default="CAD")
    pay_date: Mapped[date]
    # Only the last four digits are ever stored, so the full number can't leak.
    bank_account_last4: Mapped[str] = mapped_column(String(4))
