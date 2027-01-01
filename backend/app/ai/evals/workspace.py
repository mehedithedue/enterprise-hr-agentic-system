"""What every scoring run needs: its own database and vectors, and a place for its report."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.ai.rag.embedding.index import PolicyIndex
from app.ai.rag.embedding.reindex import make_searchable
from app.ai.setup import make_temporary_policy_index
from app.database import make_engine, migrate
from app.seeders.policies import add_policies
from app.settings import BACKEND, Settings

REPORTS = BACKEND / "eval-reports"


@contextmanager
def temporary_policies(settings: Settings) -> Iterator[tuple[Engine, PolicyIndex]]:
    """Every run starts the same, and your own data is neither used nor changed."""
    with TemporaryDirectory() as folder:
        url = f"sqlite:///{Path(folder) / 'eval.db'}"
        migrate(url)
        engine = make_engine(url)
        try:
            index = make_temporary_policy_index(settings)
            with Session(engine) as session:
                add_policies(session)
                make_searchable(session, index)
            yield engine, index
        finally:
            engine.dispose()


def save_report(name: str, report: dict[str, object]) -> None:
    now = datetime.now(UTC)
    REPORTS.mkdir(exist_ok=True)
    file = REPORTS / f"{name}-{now:%Y%m%d-%H%M%S}.json"
    report = {"at": now.isoformat(timespec="seconds")} | report
    file.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(f"\nSaved {file.relative_to(BACKEND.parent)}")
