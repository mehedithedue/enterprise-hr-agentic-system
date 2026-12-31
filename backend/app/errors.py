import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

log = logging.getLogger(__name__)


class AppError(Exception):
    """A refusal the person should see. The shape is described in docs/API.md."""

    def __init__(
        self, status: int, code: str, message: str, fields: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields


def forbidden() -> AppError:
    return AppError(403, "forbidden", "Your role can't do this.")


def not_found() -> AppError:
    return AppError(404, "not_found", "We couldn't find that.")


def invalid(fields: dict[str, str]) -> AppError:
    return AppError(422, "invalid_input", "Check the highlighted fields.", fields)


def to_response(error: AppError) -> JSONResponse:
    body: dict[str, object] = {"code": error.code, "message": error.message}
    if error.fields:
        body["fields"] = error.fields
    return JSONResponse({"error": body}, status_code=error.status)


def add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def refused(_: Request, error: AppError) -> JSONResponse:
        return to_response(error)

    @app.exception_handler(RequestValidationError)
    def wrong_input(_: Request, error: RequestValidationError) -> JSONResponse:
        # Only the message: Pydantic also offers the typed value, which may be a password.
        return to_response(invalid({str(e["loc"][-1]): e["msg"] for e in error.errors()}))

    @app.exception_handler(HTTPException)
    def no_such_route(_: Request, error: HTTPException) -> JSONResponse:
        if error.status_code == 404:
            return to_response(not_found())
        return to_response(AppError(error.status_code, "invalid_request", str(error.detail)))

    @app.exception_handler(Exception)
    def bug(request: Request, error: Exception) -> JSONResponse:
        log.error("%s %s failed", request.method, request.url.path, exc_info=error)
        message = "Something went wrong on our side. Please try again."
        return to_response(AppError(500, "internal_error", message))
