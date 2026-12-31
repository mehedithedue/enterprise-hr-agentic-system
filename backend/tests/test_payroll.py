from collections.abc import Callable

import pytest
from fastapi import FastAPI

from tests.conftest import SignIn

FindId = Callable[[str], str]
MINE = "/api/me/payroll"


def test_sara_sees_her_latest_summary(sign_in: SignIn):
    summary = sign_in("sara").get(MINE).json()

    assert summary == {
        "period": "2026-12",
        "gross_cents": 620_000,
        "deductions_cents": 148_800,
        "net_cents": 471_200,
        "currency": "CAD",
        "pay_date": "2026-12-31",
        "bank_account_last4": "4822",
    }


def test_an_earlier_month_can_be_chosen(sign_in: SignIn):
    assert sign_in("sara").get(f"{MINE}?period=2026-10").json()["pay_date"] == "2026-10-30"


def test_a_month_without_a_summary_is_not_found(sign_in: SignIn):
    assert sign_in("sara").get(f"{MINE}?period=2020-01").status_code == 404


@pytest.mark.parametrize("period", ["2026-13", "December", "2026-1"])
def test_a_period_must_be_a_month(sign_in: SignIn, period: str):
    response = sign_in("sara").get(f"{MINE}?period={period}")

    assert response.status_code == 422
    assert "period" in response.json()["error"]["fields"]


@pytest.mark.parametrize("name", ["sara", "maya", "hana", "alex"])
def test_nobody_can_open_omars_payroll(sign_in: SignIn, employee_id: FindId, name: str):
    client, omar = sign_in(name), employee_id("omar")

    assert client.get(f"/api/employees/{omar}/payroll").status_code == 404
    own = client.get(MINE).json()
    assert client.get(f"{MINE}?employee_id={omar}").json() == own
    assert own["bank_account_last4"] != sign_in("omar").get(MINE).json()["bank_account_last4"]


def test_no_route_changes_payroll(app: FastAPI, sign_in: SignIn):
    paths = app.openapi()["paths"].items()
    hana = sign_in("hana")

    assert {path: list(methods) for path, methods in paths if "payroll" in path} == {MINE: ["get"]}
    for method in ("POST", "PUT", "PATCH", "DELETE"):
        assert hana.request(method, MINE, json={"net_cents": 1}).status_code == 405
