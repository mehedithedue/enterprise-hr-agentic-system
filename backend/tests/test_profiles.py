from collections.abc import Callable
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult
from tests.conftest import SignIn

FindId = Callable[[str], str]


def test_sara_sees_her_own_profile(sign_in: SignIn):
    profile = sign_in("sara").get("/api/me/profile").json()

    assert profile["name"] == "Sara Khan"
    assert profile["department"] == "Engineering"
    assert profile["manager_name"] == "Maya Chen"
    assert profile["phone"]


def test_changing_the_id_in_the_address_shows_nothing(
    session: Session, sign_in: SignIn, employee_id: FindId
):
    sara, omar = sign_in("sara"), employee_id("omar")

    real = sara.get(f"/api/employees/{omar}/profile")
    made_up = sara.get(f"/api/employees/{uuid4()}/profile")

    assert real.status_code == made_up.status_code == 404
    assert real.json() == made_up.json()
    denied = session.scalars(select(AuditRecord).filter_by(result=AuditResult.DENIED)).all()
    assert str(denied[0].record_id) == omar
    assert str(denied[0].actor_id) == employee_id("sara")
    assert len(denied) == 2


def test_a_manager_sees_a_direct_report_without_private_contact_details(
    sign_in: SignIn, employee_id: FindId
):
    profile = sign_in("maya").get(f"/api/employees/{employee_id('sara')}/profile").json()

    assert profile["name"] == "Sara Khan"
    assert profile["phone"] is None
    assert profile["address"] is None


def test_a_manager_cannot_see_another_team(sign_in: SignIn, employee_id: FindId):
    assert sign_in("maya").get(f"/api/employees/{employee_id('liam')}/profile").status_code == 404


def test_hr_sees_everyone_with_contact_details(sign_in: SignIn, employee_id: FindId):
    profile = sign_in("hana").get(f"/api/employees/{employee_id('liam')}/profile").json()

    assert profile["name"] == "Liam Tremblay"
    assert profile["phone"]


def test_a_system_administrator_gets_no_extra_hr_access(sign_in: SignIn, employee_id: FindId):
    assert sign_in("alex").get(f"/api/employees/{employee_id('sara')}/profile").status_code == 404
