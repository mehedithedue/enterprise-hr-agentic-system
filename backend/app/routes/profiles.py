from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.routes.dependencies import CurrentActor, Database, Output
from app.services.profiles import ProfileService

router = APIRouter(prefix="/api", tags=["Profiles"])


class ProfileOut(Output):
    id: UUID
    name: str
    job_title: str
    department: str
    manager_name: str | None
    phone: str | None
    address: str | None


def profile_service(session: Database, actor: CurrentActor) -> ProfileService:
    return ProfileService(session, actor)


Profiles = Annotated[ProfileService, Depends(profile_service)]


@router.get("/me/profile")
def get_my_profile(profiles: Profiles) -> ProfileOut:
    return ProfileOut.model_validate(profiles.get_own_profile())


@router.get("/employees/{employee_id}/profile")
def get_employee_profile(employee_id: UUID, profiles: Profiles) -> ProfileOut:
    return ProfileOut.model_validate(profiles.get_profile(employee_id))
