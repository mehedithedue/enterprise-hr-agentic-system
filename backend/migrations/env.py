from alembic import context
from sqlalchemy import create_engine

import app.models  # noqa: F401  Registers every table on Base.
from app.database import Base, UtcDateTime
from app.settings import load_settings


def plain_types(kind: str, item: object, _: object) -> str | bool:
    """Keep app code out of migrations, so old ones still run after the app changes."""
    return "sa.DateTime()" if kind == "type" and isinstance(item, UtcDateTime) else False


url = context.config.attributes.get("url") or load_settings().database_url

# A plain engine, without our foreign key setting. To change a table, SQLite copies it and
# drops the old one, and that drop fails while foreign keys are on.
with create_engine(url).connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        render_item=plain_types,
    )
    with context.begin_transaction():
        context.run_migrations()
