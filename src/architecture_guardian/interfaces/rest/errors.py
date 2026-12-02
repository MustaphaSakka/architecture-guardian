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

from architecture_guardian.application.exceptions import (
    ArchitectureLoadError,
    LoadErrorCode,
    RuleCatalogError,
)

logger = logging.getLogger(__name__)

_LOAD_ERROR_STATUS: dict[LoadErrorCode, int] = {
    LoadErrorCode.WORKSPACE_NOT_FOUND: HTTPStatus.NOT_FOUND,
    LoadErrorCode.WORKSPACE_PATH_NOT_ALLOWED: HTTPStatus.FORBIDDEN,
    LoadErrorCode.WORKSPACE_EXTENSION_NOT_ALLOWED: HTTPStatus.UNPROCESSABLE_ENTITY,
    LoadErrorCode.WORKSPACE_TOO_LARGE: 413,
    LoadErrorCode.DSL_VALIDATION_FAILED: HTTPStatus.UNPROCESSABLE_ENTITY,
    LoadErrorCode.JAVA_NOT_FOUND: HTTPStatus.SERVICE_UNAVAILABLE,
    LoadErrorCode.STRUCTURIZR_WAR_NOT_FOUND: HTTPStatus.SERVICE_UNAVAILABLE,
    LoadErrorCode.STRUCTURIZR_WAR_INTEGRITY_FAILED: HTTPStatus.SERVICE_UNAVAILABLE,
    LoadErrorCode.STRUCTURIZR_TIMEOUT: HTTPStatus.SERVICE_UNAVAILABLE,
}


class ProblemDetail(BaseModel):
    """RFC 7807-style problem details returned by the REST interface."""

    model_config: ClassVar[ConfigDict] = ConfigDict(frozen=True)

    type: str
    title: str
    status: int
    detail: str
    instance: str
    code: str | None = None
    errors: list[dict[str, Any]] | None = None


def _problem_type(status_code: int, code: str | None = None) -> str:
    if code:
        return f"https://architecture-guardian/errors/{code.lower().replace('_', '-')}"
    if status_code == HTTPStatus.NOT_FOUND:
        return "https://architecture-guardian/errors/not-found"
    if status_code == HTTPStatus.UNPROCESSABLE_ENTITY:
        return "https://architecture-guardian/errors/validation-error"
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return "https://architecture-guardian/errors/internal-error"
    return "https://architecture-guardian/errors/http-error"


def problem_response(
    *,
    status_code: int,
    title: str,
    detail: str,
    instance: str,
    code: str | None = None,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    """Build a Problem Details response with a stable machine-readable code."""
    problem = ProblemDetail(
        type=_problem_type(status_code, code),
        title=title,
        status=status_code,
        detail=detail,
        instance=instance,
        code=code,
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


def _load_error_status(code: LoadErrorCode) -> int:
    return _LOAD_ERROR_STATUS.get(code, HTTPStatus.INTERNAL_SERVER_ERROR)


def _safe_error_detail(message: str, status_code: int) -> str:
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return "An internal error occurred while processing the architecture."
    return message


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
        return problem_response(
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
        return problem_response(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            title="Request Validation Error",
            detail="The request could not be validated.",
            instance=request.url.path,
            code="REQUEST_VALIDATION_FAILED",
            errors=errors,
        )

    @app.exception_handler(ArchitectureLoadError)
    async def _architecture_load_exception_handler(
        request: Request,
        exc: ArchitectureLoadError,
    ) -> JSONResponse:
        status_code = _load_error_status(exc.code)
        return problem_response(
            status_code=status_code,
            title=_status_title(status_code),
            detail=_safe_error_detail(exc.message, status_code),
            instance=request.url.path,
            code=exc.code.value,
        )

    @app.exception_handler(RuleCatalogError)
    async def _rule_catalog_exception_handler(
        request: Request,
        exc: RuleCatalogError,
    ) -> JSONResponse:
        return problem_response(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            title="Internal Server Error",
            detail="An internal error occurred while loading the rule catalog.",
            instance=request.url.path,
            code=exc.code.value,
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
        return problem_response(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            title="Internal Server Error",
            detail="An unexpected error occurred.",
            instance=request.url.path,
            code="INTERNAL_ERROR",
        )
