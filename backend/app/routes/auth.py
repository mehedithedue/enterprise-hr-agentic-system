from uuid import UUID

from fastapi import APIRouter, Request, Response
from pydantic import Field

from app.models import Role
from app.routes.dependencies import COOKIE, Database, Input, Output, SignedIn, Token
from app.services import passwords, sign_in
from app.services.permissions import Action, Actor, allowed_actions

router = APIRouter(prefix="/api/auth", tags=["Sign-in"])


class Credentials(Input):
    email: str = Field(max_length=254)
    password: str = Field(max_length=passwords.MAX_LENGTH)


class PasswordChange(Input):
    current_password: str = Field(max_length=passwords.MAX_LENGTH)
    new_password: str = Field(max_length=passwords.MAX_LENGTH)


class Me(Output):
    id: UUID
    name: str
    email: str
    role: Role
    must_change_password: bool
    permissions: list[Action]


def _me(actor: Actor) -> Me:
    return Me(
        id=actor.employee_id,
        name=actor.name,
        email=actor.email,
        role=actor.role,
        must_change_password=actor.must_change_password,
        permissions=allowed_actions(actor.role),
    )


@router.post("/sign-in")
def post_sign_in(
    credentials: Credentials, request: Request, response: Response, session: Database
) -> Me:
    actor, token = sign_in.sign_in(
        session,
        request.app.state.limiter,
        credentials.email,
        credentials.password,
        address=request.client.host if request.client else "",
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(sign_in.SESSION_LENGTH.total_seconds()),
        httponly=True,
        secure=True,  # Browsers treat http://localhost as secure too.
        samesite="lax",
    )
    return _me(actor)


@router.post("/sign-out", status_code=204)
def post_sign_out(actor: SignedIn, token: Token, response: Response, session: Database) -> None:
    sign_in.sign_out(session, actor, token or "")
    response.delete_cookie(COOKIE, httponly=True, secure=True, samesite="lax")


@router.get("/me")
def get_me(actor: SignedIn) -> Me:
    return _me(actor)


@router.post("/change-password", status_code=204)
def post_change_password(
    change: PasswordChange, actor: SignedIn, token: Token, session: Database
) -> None:
    sign_in.change_password(
        session, actor, token or "", change.current_password, change.new_password
    )
