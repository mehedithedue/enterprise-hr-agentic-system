import re
from pathlib import Path
from uuid import uuid4

import pytest

from app.models import Readers, Role
from app.services.permissions import MATRIX, Action, Actor, Decision, Record, Scope, decide

RULES = Path(__file__).parents[2] / "docs" / "RULES.md"
ROLES = [Role.EMPLOYEE, Role.MANAGER, Role.HR_ADMIN, Role.SYSTEM_ADMIN]


def person(role: Role) -> Actor:
    return Actor(account_id=uuid4(), employee_id=uuid4(), name="Someone", email="", role=role)


def matrix_in_the_docs() -> dict[str, dict[Role, frozenset[Scope]]]:
    section = RULES.read_text().split("## Role matrix")[1].split("###")[0]
    matrix = {}
    for action, cells in re.findall(r"^\| `([a-z_.]+)`[^|]*\|(.+)\|$", section, re.M):
        scopes = []
        for cell in cells.split("|"):
            words = [word.strip() for word in cell.split(",")]
            words = [Scope.NOT_OWN if w in ("never own", "except own") else w for w in words]
            scopes.append(frozenset(Scope(w[0].upper() + w[1:]) for w in words if w != "No"))
        matrix[action] = dict(zip(ROLES, scopes, strict=True))
    return matrix


def test_the_code_follows_the_role_matrix_in_the_docs():
    in_code = {action.value: roles for action, roles in MATRIX.items()}

    assert in_code == matrix_in_the_docs()
    assert set(MATRIX) == set(Action)


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize(
    ("relation", "who_may_read"),
    [
        ("self", set(ROLES)),
        ("direct report", {Role.MANAGER, Role.HR_ADMIN}),
        ("stranger", {Role.HR_ADMIN}),
    ],
)
def test_who_can_read_whose_profile(role: Role, relation: str, who_may_read: set[Role]):
    actor = person(role)
    record = Record(
        "employee",
        owner_id=actor.employee_id if relation == "self" else uuid4(),
        manager_id=actor.employee_id if relation == "direct report" else uuid4(),
    )

    expected = Decision.ALLOWED if role in who_may_read else Decision.NOT_FOUND
    assert decide(actor, Action.PROFILE_READ, record) is expected


@pytest.mark.parametrize("role", ROLES)
def test_nobody_reads_another_persons_payroll(role: Role):
    actor = person(role)
    somebody_else = Record("payroll", owner_id=uuid4(), manager_id=actor.employee_id)

    assert decide(actor, Action.PAYROLL_READ, somebody_else) is Decision.NOT_FOUND


@pytest.mark.parametrize("role", ROLES)
def test_nobody_decides_their_own_leave(role: Role):
    actor = person(role)
    own = Record("leave_request", owner_id=actor.employee_id, approver_id=actor.employee_id)

    assert decide(actor, Action.LEAVE_REQUEST_DECIDE, own) is Decision.FORBIDDEN


def test_only_the_assigned_approver_decides():
    maya, daniel = person(Role.MANAGER), person(Role.MANAGER)
    request = Record("leave_request", owner_id=uuid4(), approver_id=maya.employee_id)

    assert decide(maya, Action.LEAVE_REQUEST_DECIDE, request) is Decision.ALLOWED
    assert decide(daniel, Action.LEAVE_REQUEST_DECIDE, request) is Decision.NOT_FOUND


@pytest.mark.parametrize(
    ("readers", "who_may_read"),
    [
        (Readers.EVERYONE, set(ROLES)),
        (Readers.MANAGERS, {Role.MANAGER, Role.HR_ADMIN}),
        (Readers.HR, {Role.HR_ADMIN}),
    ],
)
def test_who_can_read_a_policy(readers: Readers, who_may_read: set[Role]):
    policy = Record("policy", readers=readers)
    allowed = {
        role
        for role in ROLES
        if decide(person(role), Action.POLICY_READ, policy) is Decision.ALLOWED
    }

    assert allowed == who_may_read
