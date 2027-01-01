from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.routes.dependencies import CurrentActor, Database, Output
from app.services.notifications import NotificationService

router = APIRouter(prefix="/api/notifications", tags=["Notifications"])


class NotificationOut(Output):
    id: UUID
    text: str
    created_at: datetime
    read: bool


class NotificationList(Output):
    items: list[NotificationOut]
    next_cursor: str | None = None


def notification_service(session: Database, actor: CurrentActor) -> NotificationService:
    return NotificationService(session, actor)


Notifications = Annotated[NotificationService, Depends(notification_service)]


@router.get("")
def get_notifications(notifications: Notifications) -> NotificationList:
    return NotificationList(
        items=[NotificationOut.model_validate(n) for n in notifications.list_own()]
    )


@router.post("/{notification_id}/read", status_code=204)
def post_notification_read(notification_id: UUID, notifications: Notifications) -> None:
    notifications.mark_read(notification_id)
