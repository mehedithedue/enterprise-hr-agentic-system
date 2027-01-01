"""Task 4.19: the main journey from start to finish, only through the API, as the screens do it."""

from datetime import date

from tests.conftest import SignIn
from tests.test_leave_decisions import decide
from tests.test_leave_requests import REQUESTS, ask, check


def test_from_a_request_to_an_approval(sign_in: SignIn, on):
    on(date(2027, 1, 4))
    sara, omar, maya = sign_in("sara"), sign_in("omar"), sign_in("maya")

    # Sara asks for more days than there are, and learns why that isn't possible.
    refused = check(sara, "2027-04-01", "2027-05-31")
    assert refused["allowed"] is False
    assert "You have 20 annual days left" in refused["problems"][0]["message"]

    # Fewer days are fine. Sending isn't approving.
    sent = ask(sara, "2027-02-01", "2027-02-03")
    assert sent["status"] == "pending_approval"
    assert sent["decision"] is None

    # Omar can't open it, and Sara can't approve it.
    assert omar.get(f"{REQUESTS}/{sent['id']}").status_code == 404
    assert decide(sara, sent["id"]).status_code == 403
    assert sara.get(f"{REQUESTS}/{sent['id']}").json()["status"] == "pending_approval"

    # Maya finds it and approves.
    inbox = maya.get(f"{REQUESTS}?scope=assigned").json()["items"]
    assert sent["id"] in [request["id"] for request in inbox]
    assert decide(maya, sent["id"], comment="Enjoy").status_code == 200

    # Sara sees who decided, and the days are used.
    mine = next(r for r in sara.get(REQUESTS).json()["items"] if r["id"] == sent["id"])
    assert mine["status"] == "approved"
    assert mine["decision"]["decided_by"]["name"] == "Maya Chen"
    balance = sara.get("/api/me/leave-balance?year=2027").json()["balances"][0]
    assert (balance["used_days"], balance["remaining_days"]) == (3, 20)
