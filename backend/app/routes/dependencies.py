from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.errors import AppError
from app.services import sign_in
from app.services.permissions import Actor

COOKIE = "session"


class Input(BaseModel):
    """A request body. Unknown fields are refused, so nobody can slip in a user ID."""

    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PersonOut(Output):
    id: UUID
    name: str


def database(request: Request) -> Iterator[Session]:
    with Session(request.app.state.engine) as session:
        yield session


Database = Annotated[Session, Depends(database)]
Token = Annotated[str | None, Cookie(alias=COOKIE)]


def signed_in(session: Database, token: Token = None) -> Actor:
    return sign_in.who_is(session, token)


# Only for the few routes someone needs while they still have a temporary password.
SignedIn = Annotated[Actor, Depends(signed_in)]


def current_actor(actor: SignedIn) -> Actor:
    if actor.must_change_password:
        raise AppError(403, "password_change_required", "Change your temporary password first.")
    return actor


CurrentActor = Annotated[Actor, Depends(current_actor)]
