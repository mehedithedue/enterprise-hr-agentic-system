"""Make published policies searchable. Run it with `make index`, while Chroma runs.

It embeds only what is new or changed, so it costs nothing to run it again.
"""

import time

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.rag.chunking.chunks import chunks_of
from app.ai.rag.embedding.index import PolicyIndex
from app.ai.setup import make_policy_index
from app.database import make_engine
from app.errors import AppError
from app.models import Policy, PolicyStatus
from app.settings import load_settings

PATIENCE = 15  # Seconds. `make dev` starts Chroma at the same moment, and it needs a few.


def make_searchable(session: Session, index: PolicyIndex) -> int:
    """Embeds what is new or changed, such as after another model or another way of chunking."""
    policies = session.scalars(select(Policy).options(selectinload(Policy.sections))).all()
    published = {p.id: chunks_of(p) for p in policies if p.status is PolicyStatus.PUBLISHED}
    retired = [p.id for p in policies if p.status is PolicyStatus.RETIRED]
    session.commit()  # Nothing stays open in the database while we wait for the model.
    return index.sync(published, retired)


def main() -> None:
    settings = load_settings()
    engine = make_engine(settings.database_url, settings.database_busy_timeout_ms)
    index = make_policy_index(settings)
    with Session(engine) as session:
        give_up = time.monotonic() + PATIENCE
        while time.monotonic() < give_up:
            try:
                print(f"Embedded {make_searchable(session, index)} new or changed chunks.")
                return
            except AppError:
                time.sleep(1)
    # The rest of the app works without search, so this doesn't stop it from starting.
    print("Policy search isn't ready. Check the warnings above, then run `make index` again.")


if __name__ == "__main__":
    main()
