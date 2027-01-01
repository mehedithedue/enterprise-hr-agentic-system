from datetime import datetime
from uuid import UUID

from fastapi import APIRouter

from app.models import AuditResult
from app.routes.dependencies import CurrentActor, Database, Output, PersonOut
from app.services.audit_history import AuditHistoryService

router = APIRouter(prefix="/api/audit", tags=["Audit history"])


class AuditRecordOut(Output):
    id: UUID
    at: datetime
    actor: PersonOut | None
    action: str
    record_type: str
    record_id: UUID | None
    result: AuditResult
    reason: str | None


class AuditRecordList(Output):
    items: list[AuditRecordOut]
    next_cursor: str | None = None


@router.get("")
def get_audit_history(session: Database, actor: CurrentActor) -> AuditRecordList:
    records = AuditHistoryService(session, actor).list_newest()
    return AuditRecordList(items=[AuditRecordOut.model_validate(record) for record in records])
