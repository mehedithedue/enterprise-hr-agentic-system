"""Services called directly, with no web request. The assistant's tools will use them this way."""

from collections.abc import Callable
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from app.errors import AppError
from app.models import Role
from app.services.accounts import AccountService
from app.services.permissions import Actor
from app.services.profiles import ProfileService

As = Callable[[str], Actor]
FindId = Callable[[str], str]


def test_a_profile_service_answers_for_the_person_it_was_made_for(session: Session, actor: As):
    assert ProfileService(session, actor("sara")).get_own_profile().name == "Sara Khan"
    assert ProfileService(session, actor("omar")).get_own_profile().name == "Omar Haddad"


def test_a_profile_service_refuses_another_persons_id(
    session: Session, actor: As, employee_id: FindId
):
    profiles = ProfileService(session, actor("sara"))

    with pytest.raises(AppError) as refused:
        profiles.get_profile(UUID(employee_id("omar")))

    assert refused.value.status == 404


def test_an_account_service_works_for_a_system_administrator(session: Session, actor: As):
    accounts = AccountService(session, actor("alex"))

    changeable = {a.email: accounts.can_change(a) for a in accounts.list_accounts()}

    assert changeable["sara@example.com"] is True
    assert changeable["alex@example.com"] is False


def test_an_account_service_refuses_everyone_else(session: Session, actor: As, employee_id: FindId):
    accounts = AccountService(session, actor("sara"))

    with pytest.raises(AppError) as refused:
        accounts.create(UUID(employee_id("priya")), "priya@example.com", Role.HR_ADMIN)

    assert refused.value.status == 403
