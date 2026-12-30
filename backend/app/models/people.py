from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, UtcDateTime, one_of


class Role(StrEnum):
    EMPLOYEE = "employee"
    MANAGER = "manager"
    HR_ADMIN = "hr_admin"
    SYSTEM_ADMIN = "system_admin"


class Department(HasId, Base):
    __tablename__ = "departments"

    name: Mapped[str] = mapped_column(String(100), unique=True)


class Employee(HasId, Base):
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint("manager_id != id", name="manager_is_someone_else"),
        CheckConstraint("backup_approver_id != id", name="backup_is_someone_else"),
    )

    name: Mapped[str] = mapped_column(String(200))
    job_title: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(50))
    address: Mapped[str] = mapped_column(String(500))
    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id"), index=True)
    manager_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), index=True)
    # Decides requests in this person's place while they are away.
    backup_approver_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"))

    department: Mapped[Department] = relationship()
    manager: Mapped["Employee | None"] = relationship(
        foreign_keys=[manager_id], remote_side="Employee.id"
    )


class Account(HasId, Base):
    __tablename__ = "accounts"

    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), unique=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(one_of(Role, "role"))
    active: Mapped[bool] = mapped_column(default=True)
    must_change_password: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=lambda: datetime.now(UTC))

    employee: Mapped[Employee] = relationship()
