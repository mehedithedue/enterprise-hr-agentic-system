from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request, Response

from app.ai.rag.embedding.index import PolicyIndex
from app.ai.setup import NewEngine, make_engine_factory, make_policy_index
from app.database import make_engine
from app.errors import AppError, add_error_handlers, to_response
from app.routes import (
    accounts,
    audit,
    auth,
    chats,
    leave,
    notifications,
    payroll,
    policies,
    profiles,
    tickets,
)
from app.services.sign_in import AttemptLimiter
from app.settings import Settings, load_settings


def from_our_own_site(request: Request) -> bool:
    """Browsers say where a request came from, and a web page can't fake it."""
    site = request.headers.get("sec-fetch-site")
    if site:
        return site in ("same-origin", "none")
    origin = request.headers.get("origin")
    # Neither header means it isn't a browser, so there is no signed-in browser to trick.
    return origin is None or urlsplit(origin).netloc == request.headers.get("host")


def create_app(
    settings: Settings,
    policy_index: PolicyIndex | None = None,
    new_engine: NewEngine | None = None,
) -> FastAPI:
    engine = make_engine(settings.database_url, settings.database_busy_timeout_ms)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        yield
        engine.dispose()

    app = FastAPI(title="HR Assistant API", lifespan=lifespan)
    app.state.engine = engine
    app.state.limiter = AttemptLimiter()
    app.state.policy_index = policy_index or make_policy_index(settings)
    app.state.new_engine = new_engine or make_engine_factory(settings, app.state.policy_index)
    add_error_handlers(app)

    @app.middleware("http")
    async def protect(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if request.method not in ("GET", "HEAD", "OPTIONS") and not from_our_own_site(request):
            message = "This request came from another website."
            return to_response(AppError(403, "wrong_origin", message))
        response = await call_next(request)
        # HR answers must not stay in a shared computer's browser cache.
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(accounts.router)
    app.include_router(profiles.router)
    app.include_router(leave.router)
    app.include_router(payroll.router)
    app.include_router(tickets.router)
    app.include_router(policies.router)
    app.include_router(chats.router)
    app.include_router(notifications.router)
    app.include_router(audit.router)
    return app


app = create_app(load_settings())
