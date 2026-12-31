from collections.abc import Callable
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditRecord, AuditResult
from tests.conftest import SignIn
from tests.pdfs import make_pdf

POLICIES = "/api/policies"
DETAILS = {
    "title": "Annual leave",
    "category": "leave",
    "version": "1.0",
    "effective_date": "2027-01-01",
    "readers": "everyone",
}
PDF = make_pdf(
    "Read this before you plan your year.",
    "Everyone gets 20 annual days.",
    "Carry-over: up to 5 unused days move to next year.",
)


def add(client: TestClient, pdf: bytes = PDF, name: str = "leave.pdf", **details: str) -> Response:
    return client.post(POLICIES, data=DETAILS | details, files={"pdf": (name, pdf)})


@pytest.fixture
def hana(sign_in: SignIn) -> TestClient:
    return sign_in("hana")


@pytest.fixture
def publish(hana: TestClient) -> Callable[..., str]:
    def add_and_publish(text: str | None = None, **details: str) -> str:
        created = add(hana, make_pdf(text) if text else PDF, **details)
        assert created.status_code == 201, created.text
        policy_id = created.json()["id"]
        assert hana.post(f"{POLICIES}/{policy_id}/publish").status_code == 200
        return policy_id

    return add_and_publish


def titles(client: TestClient) -> list[tuple[str, str, str]]:
    items = client.get(POLICIES).json()["items"]
    return [(p["title"], p["version"], p["status"]) for p in items]


def found(client: TestClient, words: str) -> list[tuple[str, int]]:
    response = client.get(f"{POLICIES}/search", params={"q": words})
    assert response.status_code == 200, response.text
    return [(hit["policy"]["title"], hit["page"]) for hit in response.json()["items"]]


def test_hr_adds_a_policy_and_it_starts_as_a_draft(hana: TestClient, sign_in: SignIn):
    policy = add(hana).json()
    policy_id = policy.pop("id")

    assert policy == DETAILS | {"status": "draft", "file_name": "leave.pdf", "can_open": True}
    sara = sign_in("sara")
    assert titles(sara) == []
    assert found(sara, "carry-over") == []
    assert sara.get(f"{POLICIES}/{policy_id}").status_code == 404
    assert sara.get(f"{POLICIES}/{policy_id}/file").status_code == 404
    assert hana.get(f"{POLICIES}/{policy_id}/file").content == PDF


def test_a_published_policy_can_be_read_and_searched(sign_in: SignIn, publish):
    policy_id = publish()
    sara = sign_in("sara")

    assert titles(sara) == [("Annual leave", "1.0", "published")]
    file = sara.get(f"{POLICIES}/{policy_id}/file")
    assert file.content == PDF
    assert file.headers["content-type"] == "application/pdf"
    assert file.headers["cache-control"] == "no-store"
    hits = sara.get(f"{POLICIES}/search", params={"q": "Unused DAYS"}).json()["items"]
    assert hits == [
        {
            "policy": {"id": policy_id, "title": "Annual leave", "version": "1.0"},
            "page": page,
            "score": score,
        }
        for page, score in [(3, 1.0), (2, 0.5)]  # Page 2 only has "days"
    ]


@pytest.mark.parametrize(
    ("pdf", "reason"),
    [
        (b"", "isn't a PDF"),
        (b"MZ this is a program", "isn't a PDF"),
        (b"%PDF-1.7 broken", "can't read"),
        (make_pdf("", ""), "scan"),
        (b"%PDF-" + b"0" * (10 * 1024 * 1024), "10 MB"),
    ],
    ids=["empty", "another type", "broken", "scanned", "too big"],
)
def test_a_file_we_can_not_use_is_explained(hana: TestClient, pdf: bytes, reason: str):
    response = add(hana, pdf)

    assert response.status_code == 422
    assert reason in response.json()["error"]["fields"]["pdf"]
    assert titles(hana) == []


def test_a_file_name_can_not_choose_a_path_or_a_header(hana: TestClient):
    policy = add(hana, name='../../"été"; x=1.pdf').json()

    assert "/" not in policy["file_name"]
    sent = hana.get(f"{POLICIES}/{policy['id']}/file").headers["content-disposition"]
    assert sent.startswith("inline; filename*=utf-8''")
    assert sent.count(";") == 1


@pytest.mark.parametrize("missing", ["readers", "category", "title", "version", "effective_date"])
def test_a_policy_needs_every_detail(hana: TestClient, missing: str):
    details = {field: value for field, value in DETAILS.items() if field != missing}

    response = hana.post(POLICIES, data=details, files={"pdf": ("leave.pdf", PDF)})

    assert response.status_code == 422
    assert missing in response.json()["error"]["fields"]
    assert titles(hana) == []


@pytest.mark.parametrize("field", ["title", "version"])
def test_empty_details_are_refused(hana: TestClient, field: str):
    response = add(hana, **{field: "   "})

    assert response.status_code == 422
    assert field in response.json()["error"]["fields"]


def test_a_private_policy_is_only_for_its_readers(session: Session, sign_in: SignIn, publish):
    private = publish(title="Pay reviews", readers="managers", text="Reviews happen in April.")
    for_hr = publish(title="Investigations", readers="hr", text="Reviews are confidential.")

    # The same words: what each person finds, sees listed, and can open.
    seen = {}
    for name in ("sara", "maya", "hana", "alex"):
        client = sign_in(name)
        opened = [client.get(f"{POLICIES}/{p}/file").status_code for p in (private, for_hr)]
        seen[name] = (sorted(found(client, "reviews")), len(titles(client)), opened)

    assert seen == {
        "sara": ([], 0, [404, 404]),
        "maya": ([("Pay reviews", 1)], 1, [200, 404]),
        "hana": ([("Investigations", 1), ("Pay reviews", 1)], 2, [200, 200]),
        "alex": ([], 2, [404, 404]),  # Can change who reads them, so sees that they exist
    }
    denied = select(AuditRecord).filter_by(action="policy.read", result=AuditResult.DENIED)
    assert len(session.scalars(denied).all()) == 5


def test_a_hidden_policy_looks_like_one_that_does_not_exist(sign_in: SignIn, publish):
    private = publish(readers="hr")
    sara = sign_in("sara")

    hidden, missing = (sara.get(f"{POLICIES}/{p}") for p in (private, uuid4()))

    assert (hidden.status_code, hidden.json()) == (missing.status_code, missing.json())


def test_a_retired_policy_is_never_found(hana: TestClient, sign_in: SignIn, publish):
    policy_id = publish()

    assert hana.post(f"{POLICIES}/{policy_id}/retire").json()["status"] == "retired"

    assert found(sign_in("sara"), "carry-over") == []
    assert titles(sign_in("sara")) == []
    assert found(hana, "carry-over") == []  # HR can open it, but search quotes only current text
    assert titles(hana) == [("Annual leave", "1.0", "retired")]


def test_a_new_version_replaces_the_old_one(hana: TestClient, sign_in: SignIn, publish):
    publish()
    publish(version="2.0", text="Up to 8 unused days move to next year.")

    assert titles(sign_in("sara")) == [("Annual leave", "2.0", "published")]
    assert sorted(titles(hana)) == [
        ("Annual leave", "1.0", "retired"),
        ("Annual leave", "2.0", "published"),
    ]


def test_the_same_version_can_not_be_added_twice(hana: TestClient):
    add(hana)

    response = add(hana)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "policy_exists"


def test_a_retired_policy_stays_retired(hana: TestClient, publish):
    policy_id = publish()
    hana.post(f"{POLICIES}/{policy_id}/retire")

    for step in ("publish", "retire"):
        response = hana.post(f"{POLICIES}/{policy_id}/{step}")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "invalid_status_change"


def test_only_hr_manages_policies(session: Session, sign_in: SignIn, publish):
    policy_id = publish()

    for name in ("sara", "maya", "alex"):
        client = sign_in(name)
        answers = [
            add(client, title="Free Fridays"),
            client.post(f"{POLICIES}/{policy_id}/publish"),
            client.post(f"{POLICIES}/{policy_id}/retire"),
        ]
        assert [a.status_code for a in answers] == [403, 403, 403]

    assert titles(sign_in("sara")) == [("Annual leave", "1.0", "published")]
    records = session.scalars(
        select(AuditRecord).where(AuditRecord.record_type == "policy").order_by(AuditRecord.at)
    ).all()
    allowed = [r.action for r in records if r.result == AuditResult.ALLOWED]
    assert allowed == ["policy.create", "policy.publish"]
    assert len(records) == 2 + 9


@pytest.mark.parametrize("words", ["pension", "the of a", "?!"])
def test_words_that_match_nothing_find_nothing(sign_in: SignIn, publish, words: str):
    publish()

    assert found(sign_in("sara"), words) == []


@pytest.mark.parametrize("name", ["hana", "alex"])
def test_changing_the_readers_works_at_once_in_both_directions(
    session: Session, sign_in: SignIn, publish, name: str
):
    policy_id = publish(readers="managers")
    changer, sara = sign_in(name), sign_in("sara")

    def sara_gets() -> tuple[int, int, bool]:
        file = sara.get(f"{POLICIES}/{policy_id}/file").status_code
        return file, len(titles(sara)), bool(found(sara, "unused days"))

    assert sara_gets() == (404, 0, False)

    opened = changer.patch(f"{POLICIES}/{policy_id}", json={"readers": "everyone"})
    assert (opened.status_code, opened.json()["readers"]) == (200, "everyone")
    assert sara_gets() == (200, 1, True)

    changer.patch(f"{POLICIES}/{policy_id}", json={"readers": "managers"})
    assert sara_gets() == (404, 0, False)

    changes = session.scalars(select(AuditRecord).filter_by(action="policy.change_readers")).all()
    assert sorted(change.reason for change in changes) == [
        "from everyone to managers",
        "from managers to everyone",
    ]


def test_a_system_administrator_opens_a_pdf_only_as_one_of_its_readers(sign_in: SignIn, publish):
    policy_id = publish(readers="hr")
    alex = sign_in("alex")

    assert alex.get(f"{POLICIES}/{policy_id}").json()["can_open"] is False
    assert alex.get(f"{POLICIES}/{policy_id}/file").status_code == 404

    alex.patch(f"{POLICIES}/{policy_id}", json={"readers": "everyone"})

    assert alex.get(f"{POLICIES}/{policy_id}").json()["can_open"] is True
    assert alex.get(f"{POLICIES}/{policy_id}/file").status_code == 200


@pytest.mark.parametrize("name", ["sara", "maya"])
def test_nobody_else_changes_the_readers(session: Session, sign_in: SignIn, publish, name: str):
    policy_id = publish(readers="everyone")

    response = sign_in(name).patch(f"{POLICIES}/{policy_id}", json={"readers": "hr"})

    assert response.status_code == 403
    assert titles(sign_in("sara")) == [("Annual leave", "1.0", "published")]
    record = session.scalars(select(AuditRecord).filter_by(action="policy.change_readers")).one()
    assert record.result == AuditResult.DENIED


@pytest.mark.parametrize("body", [{}, {"readers": "friends"}, {"readers": "hr", "title": "New"}])
def test_only_known_readers_can_be_chosen(hana: TestClient, publish, body: dict):
    policy_id = publish()

    assert hana.patch(f"{POLICIES}/{policy_id}", json=body).status_code == 422
    assert hana.get(f"{POLICIES}/{policy_id}").json()["readers"] == "everyone"


def test_the_readers_of_a_retired_policy_can_not_change(hana: TestClient, publish):
    policy_id = publish()
    hana.post(f"{POLICIES}/{policy_id}/retire")

    response = hana.patch(f"{POLICIES}/{policy_id}", json={"readers": "hr"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "invalid_status_change"
