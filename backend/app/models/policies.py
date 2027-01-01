from datetime import date
from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, one_of


class PolicyCategory(StrEnum):
    LEAVE = "leave"
    ATTENDANCE = "attendance"
    BENEFITS = "benefits"
    CONDUCT = "conduct"
    ONBOARDING = "onboarding"
    OTHER = "other"


class PolicyStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    RETIRED = "retired"


class Readers(StrEnum):
    EVERYONE = "everyone"
    MANAGERS = "managers"
    HR = "hr"


class Policy(HasId, Base):
    __tablename__ = "policies"
    __table_args__ = (UniqueConstraint("title", "version"),)

    title: Mapped[str] = mapped_column(String(200))
    code: Mapped[str | None] = mapped_column(String(50))  # The policy ID printed in the PDF
    category: Mapped[PolicyCategory] = mapped_column(one_of(PolicyCategory, "category"))
    version: Mapped[str] = mapped_column(String(20))
    effective_date: Mapped[date]
    # No default: someone must choose, so a private policy is never published by accident.
    readers: Mapped[Readers] = mapped_column(one_of(Readers, "readers"))
    status: Mapped[PolicyStatus] = mapped_column(
        one_of(PolicyStatus, "status"), default=PolicyStatus.DRAFT
    )
    file_name: Mapped[str] = mapped_column(String(200))
    # Kept here and not in a folder, so nothing can reach it without asking for the policy. Only
    # loaded when someone opens it.
    pdf: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)

    sections: Mapped[list["PolicySection"]] = relationship(
        back_populates="policy", order_by="PolicySection.position"
    )


class PolicySection(HasId, Base):
    __tablename__ = "policy_sections"
    __table_args__ = (UniqueConstraint("policy_id", "position"),)

    policy_id: Mapped[UUID] = mapped_column(ForeignKey("policies.id"))
    position: Mapped[int]
    number: Mapped[str | None] = mapped_column(String(20))
    heading: Mapped[str] = mapped_column(String(300))
    page: Mapped[int]  # Where it starts
    text: Mapped[str] = mapped_column(Text)

    policy: Mapped[Policy] = relationship(back_populates="sections")
