from datetime import date
from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, HasId, one_of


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
    version: Mapped[str] = mapped_column(String(20))
    effective_date: Mapped[date]
    # No default: someone must choose, so a private policy is never published by accident.
    readers: Mapped[Readers] = mapped_column(one_of(Readers, "readers"))
    status: Mapped[PolicyStatus] = mapped_column(
        one_of(PolicyStatus, "status"), default=PolicyStatus.DRAFT
    )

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
    text: Mapped[str] = mapped_column(Text)

    policy: Mapped[Policy] = relationship(back_populates="sections")
