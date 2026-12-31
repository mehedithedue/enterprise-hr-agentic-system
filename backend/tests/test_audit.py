import pytest
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult


@pytest.fixture
def record(session: Session) -> AuditRecord:
    record = AuditRecord(action="sign_in", record_type="account", result=AuditResult.DENIED)
    session.add(record)
    session.commit()
    return record


def test_an_audit_record_cannot_be_changed(session: Session, record: AuditRecord):
    record.result = AuditResult.ALLOWED

    with pytest.raises(RuntimeError, match="never changed"):
        session.commit()


def test_an_audit_record_cannot_be_deleted(session: Session, record: AuditRecord):
    session.delete(record)

    with pytest.raises(RuntimeError, match="never changed"):
        session.commit()
