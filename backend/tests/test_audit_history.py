from datetime import date

from fastapi.testclient import TestClient

from tests.conftest import SignIn
from tests.test_leave_decisions import decide
from tests.test_leave_requests import ask


def kinds(client: TestClient) -> set[str]:
    return {record["record_type"] for record in client.get("/api/audit").json()["items"]}


def test_hr_sees_hr_events_and_the_system_administrator_sees_accounts(sign_in: SignIn, on):
    on(date(2027, 1, 4))
    sara, hana, alex = sign_in("sara"), sign_in("hana"), sign_in("alex")
    request_id = ask(sara, "2027-02-01", "2027-02-03")["id"]
    decide(sara, request_id)  # Refused, and saved too
    alex.post("/api/accounts", json={"employee_id": request_id, "email": "x", "role": "employee"})

    assert kinds(hana) == {"leave_request"}
    assert kinds(alex) == {"account"}
    newest = hana.get("/api/audit").json()["items"][0]
    assert newest.pop("id") and newest.pop("at").endswith("Z") and newest.pop("actor")["id"]
    assert newest == {
        "action": "leave_request.decide",
        "record_type": "leave_request",
        "record_id": request_id,
        "result": "denied",
        "reason": "forbidden",
    }


def test_nobody_else_reads_the_history(sign_in: SignIn):
    assert [sign_in(name).get("/api/audit").status_code for name in ("sara", "maya")] == [403, 403]


def test_the_history_is_read_only(sign_in: SignIn):
    hana = sign_in("hana")
    sign_in("sara").get("/api/audit")  # Refused, so there is something to read
    record = hana.get("/api/audit").json()["items"][0]["id"]

    for method in ("PUT", "PATCH", "DELETE", "POST"):
        assert hana.request(method, "/api/audit").status_code == 405
        assert hana.request(method, f"/api/audit/{record}").status_code == 404
