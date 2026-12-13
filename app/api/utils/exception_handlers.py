"""Translate application failures into the existing public HTTP contract."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    ApplicationError,
    AuthenticationError,
    BadRequest,
    Conflict,
    Forbidden,
    InvalidAccessToken,
    InvalidInput,
    NotFound,
    RateLimited,
    Unavailable,
)

STATUS = {
    AuthenticationError: 401,
    InvalidAccessToken: 401,
    BadRequest: 400,
    Conflict: 409,
    Forbidden: 403,
    InvalidInput: 422,
    NotFound: 404,
    RateLimited: 429,
    Unavailable: 503,
}


async def application_error(
    _request: Request, exc: ApplicationError
) -> JSONResponse:
    headers = {}
    if isinstance(exc, InvalidAccessToken):
        headers["WWW-Authenticate"] = "Bearer"
    if isinstance(exc, RateLimited):
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=STATUS[type(exc)],
        content={"detail": str(exc)},
        headers=headers,
    )


async def validation_error(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Never echo passwords or tokens from Pydantic's raw `input` field.
    errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


def setup_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApplicationError, application_error)
    app.add_exception_handler(RequestValidationError, validation_error)
