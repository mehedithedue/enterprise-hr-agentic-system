"""Adds audit records. There is no function to change or delete one, on purpose."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult


def add(
    session: Session,
    action: str,
    result: AuditResult,
    *,
    record_type: str,
    actor_id: UUID | None = None,
    record_id: UUID | None = None,
    reason: str | None = None,
) -> None:
    """The caller commits, so an action and its audit record are saved together or not at all."""
    session.add(
        AuditRecord(
            action=str(action),
            result=result,
            record_type=record_type,
            actor_id=actor_id,
            record_id=record_id,
            reason=reason,
        )
    )
