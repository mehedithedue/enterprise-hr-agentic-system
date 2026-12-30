from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import (
    DateTime,
    Dialect,
    Engine,
    Enum,
    MetaData,
    TypeDecorator,
    create_engine,
    event,
)
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import ConnectionPoolEntry

from app.settings import BACKEND


class Base(DeclarativeBase):
    # Every constraint gets a predictable name, so a later migration can change it.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class HasId:
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)


class UtcDateTime(TypeDecorator[datetime]):
    """SQLite drops the timezone, so times are saved in UTC and marked as UTC when read."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("A time needs a timezone")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else value.replace(tzinfo=UTC)


def one_of(choices: type[StrEnum], name: str) -> Enum:
    """Text that must be one of the choices. Works the same in SQLite and PostgreSQL."""
    return Enum(
        choices,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=30,
        values_callable=lambda members: [member.value for member in members],
    )


def make_engine(url: str, busy_timeout_ms: int = 5000) -> Engine:
    engine = create_engine(url)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def set_safety_settings(connection: DBAPIConnection, _: ConnectionPoolEntry) -> None:
            # SQLite forgets foreign_keys and busy_timeout for every new connection.
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("PRAGMA journal_mode = WAL")
            cursor.execute(f"PRAGMA busy_timeout = {int(busy_timeout_ms)}")
            cursor.close()

    return engine


def migrate(url: str) -> None:
    """Bring the database up to the newest migration."""
    config = Config(BACKEND / "alembic.ini")
    config.attributes["url"] = url
    command.upgrade(config, "head")
