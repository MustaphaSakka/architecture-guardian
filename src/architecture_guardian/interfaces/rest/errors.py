"""Centralized REST error handling using Problem Details responses."""

from __future__ import annotations

import logging
from http import HTTPStatus
from typing import Any, ClassVar

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class ProblemDetail(BaseModel):
    """RFC 7807-style problem details returned by the REST interface."""

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    type: str
    title: str
    status: int
    detail: str
    instance: str
    errors: list[dict[str, Any]] | None = None


def _problem_type(status_code: int) -> str:
    if status_code == HTTPStatus.NOT_FOUND:
        return "https://architecture-guardian/errors/not-found"
    if status_code == HTTPStatus.UNPROCESSABLE_ENTITY:
        return "https://architecture-guardian/errors/validation-error"
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return "https://architecture-guardian/errors/internal-error"
    return "https://architecture-guardian/errors/http-error"


def _problem_response(
    *,
    status_code: int,
    title: str,
    detail: str,
    instance: str,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    problem = ProblemDetail(
        type=_problem_type(status_code),
        title=title,
        status=status_code,
        detail=detail,
        instance=instance,
        errors=errors,
    )
    return JSONResponse(
        status_code=status_code,
        content=problem.model_dump(),
        media_type="application/problem+json",
    )


def _status_title(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).phrase
    except ValueError:
        return "HTTP Error"


def register_exception_handlers(app: FastAPI) -> None:
    """Register coherent error handlers for the REST interface."""

    @app.exception_handler(StarletteHTTPException)
    async def _http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        status_code = exc.status_code
        if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
            detail = "An unexpected error occurred."
        elif isinstance(exc.detail, str):
            detail = exc.detail
        else:
            detail = "HTTP error."
        return _problem_response(
            status_code=status_code,
            title=_status_title(status_code),
            detail=detail,
            instance=request.url.path,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        errors = [
            {
                "loc": list(error["loc"]),
                "msg": error["msg"],
                "type": error["type"],
            }
            for error in exc.errors()
        ]
        return _problem_response(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            title="Request Validation Error",
            detail="The request could not be validated.",
            instance=request.url.path,
            errors=errors,
        )

    @app.exception_handler(Exception)
    async def _unhandled_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        logger.exception(
            "Unhandled exception while processing %s %s",
            request.method,
            request.url.path,
        )
        return _problem_response(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            title="Internal Server Error",
            detail="An unexpected error occurred.",
            instance=request.url.path,
        )
