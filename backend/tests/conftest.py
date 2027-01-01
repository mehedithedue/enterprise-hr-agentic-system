from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path
from shutil import copyfile

import pytest
from argon2 import PasswordHasher
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app import clock
from app.ai.agent.engine import Text
from app.ai.rag.embedding.index import PolicyIndex
from app.database import make_engine, migrate
from app.main import create_app
from app.models import Employee
from app.seeders.company import seed
from app.seeders.demo_logins import set_up_demo_logins
from app.services import passwords
from app.services.permissions import Actor
from app.services.sign_in import AttemptLimiter
from app.services.sign_in import sign_in as start_session
from app.settings import Settings
from tests.fakes import FakeEmbedder, FakeEngine, FakeVectorStore

SignIn = Callable[[str], TestClient]


@pytest.fixture(scope="session")
def migrated_file(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An empty database built once by the real migrations."""
    file = tmp_path_factory.mktemp("migrated") / "empty.db"
    migrate(f"sqlite:///{file}")
    return file


@pytest.fixture
def url(tmp_path: Path, migrated_file: Path) -> str:
    """A new database for each test."""
    return f"sqlite:///{copyfile(migrated_file, tmp_path / 'test.db')}"


@pytest.fixture
def engine(url: str) -> Iterator[Engine]:
    engine = make_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def logins(session: Session, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """The made-up company with its demo accounts. Maps each email to its password."""
    # Real settings are slow on purpose, which would only slow the tests down.
    fast = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    monkeypatch.setattr(passwords, "hasher", fast)
    seed(session)
    return set_up_demo_logins(session)


@pytest.fixture
def embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture
def vectors() -> FakeVectorStore:
    return FakeVectorStore()


@pytest.fixture
def index(embedder: FakeEmbedder, vectors: FakeVectorStore) -> PolicyIndex:
    return PolicyIndex(embedder, vectors, cut_off=0.2)


@pytest.fixture
def engine_of_chat() -> FakeEngine:
    return FakeEngine(Text("Hello "), Text("there."))


@pytest.fixture
def app(
    url: str, logins: dict[str, str], index: PolicyIndex, engine_of_chat: FakeEngine
) -> FastAPI:
    settings = Settings(_env_file=None, database_url=url)
    return create_app(settings, index, lambda session, actor: engine_of_chat)


@pytest.fixture
def visitor(app: FastAPI) -> TestClient:
    """A browser with nobody signed in."""
    return TestClient(app, base_url="https://testserver")


@pytest.fixture
def sign_in(app: FastAPI, logins: dict[str, str]) -> SignIn:
    def as_person(first_name: str) -> TestClient:
        client = TestClient(app, base_url="https://testserver")
        email = f"{first_name}@example.com"
        response = client.post(
            "/api/auth/sign-in", json={"email": email, "password": logins[email]}
        )
        assert response.status_code == 200, response.text
        return client

    return as_person


@pytest.fixture
def employee_id(session: Session, logins: dict[str, str]) -> Callable[[str], str]:
    def find(first_name: str) -> str:
        name = Employee.name.startswith(first_name.title() + " ")
        return str(session.scalars(select(Employee.id).where(name)).one())

    return find


@pytest.fixture
def actor(session: Session, logins: dict[str, str]) -> Callable[[str], Actor]:
    """A signed-in person without a browser, for calling a service the way a tool will."""

    def as_person(first_name: str) -> Actor:
        email = f"{first_name}@example.com"
        return start_session(session, AttemptLimiter(), email, logins[email], address="")[0]

    return as_person


@pytest.fixture
def on(monkeypatch: pytest.MonkeyPatch) -> Callable[[date], None]:
    """Chooses what day it is."""
    return lambda day: monkeypatch.setattr(clock, "today", lambda: day)
