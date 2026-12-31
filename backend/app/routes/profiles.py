from uuid import UUID

from fastapi import APIRouter

from app.routes.dependencies import CurrentActor, Database, Output
from app.services.profiles import get_profile

router = APIRouter(prefix="/api", tags=["Profiles"])


class ProfileOut(Output):
    id: UUID
    name: str
    job_title: str
    department: str
    manager_name: str | None
    phone: str | None
    address: str | None


@router.get("/me/profile")
def get_my_profile(actor: CurrentActor, session: Database) -> ProfileOut:
    return ProfileOut.model_validate(get_profile(session, actor, actor.employee_id))


@router.get("/employees/{employee_id}/profile")
def get_employee_profile(employee_id: UUID, actor: CurrentActor, session: Database) -> ProfileOut:
    return ProfileOut.model_validate(get_profile(session, actor, employee_id))
