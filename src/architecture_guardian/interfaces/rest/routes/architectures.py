"""M6 architecture REST routes: thin adapters over existing use cases."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import JSONResponse, PlainTextResponse

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.reporting import ReportFormat
from architecture_guardian.interfaces.rest.dependencies import RestServices, get_rest_services
from architecture_guardian.interfaces.rest.errors import ProblemDetail
from architecture_guardian.interfaces.rest.schemas.architectures import (
    AnalyzeRequest,
    WorkspaceRequest,
)
from architecture_guardian.interfaces.rest.schemas.report import ReportResponse

router = APIRouter(prefix="/api/v1/architectures", tags=["architectures"])

ReportFormatQuery = Literal["json", "markdown"]

_ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    403: {"model": ProblemDetail, "description": "Workspace path is not allowed."},
    404: {"model": ProblemDetail, "description": "Workspace was not found."},
    413: {"model": ProblemDetail, "description": "Request body or workspace is too large."},
    422: {"model": ProblemDetail, "description": "Request or DSL validation failed."},
    500: {"model": ProblemDetail, "description": "Internal or rule catalog error."},
    503: {"model": ProblemDetail, "description": "Structurizr or Java is unavailable."},
}

_RESPONSES: dict[int | str, dict[str, object]] = {
    200: {
        "content": {
            "text/markdown": {"schema": {"type": "string"}},
        }
    },
    **_ERROR_RESPONSES,
}


def _format(value: str) -> ReportFormat:
    return ReportFormat(value)


def _success_response(text: str, report_format: ReportFormat) -> Response:
    if report_format is ReportFormat.MARKDOWN:
        return PlainTextResponse(content=text, media_type="text/markdown")
    payload = ReportResponse.model_validate_json(text)
    return JSONResponse(content=payload.model_dump(mode="json"))


@router.post(
    "/load",
    response_model=ReportResponse,
    responses=_RESPONSES,
    summary="Load and validate a Structurizr workspace",
    description=(
        "Load, validate and map a Structurizr DSL workspace without running rules. "
        "Use ?format=markdown for a human-readable report."
    ),
)
async def load_architecture(
    body: WorkspaceRequest,
    services: Annotated[RestServices, Depends(get_rest_services)],
    report_format: Annotated[ReportFormatQuery, Query(alias="format")] = "json",
) -> Response:
    """Delegate loading to the existing use case, then render the report."""
    source = WorkspaceSource(path=body.workspace_path)
    loaded = await services.load_architecture.execute(source)
    text = services.report_service.render_load(
        loaded,
        report_format=_format(report_format),
    )
    return _success_response(text, _format(report_format))


@router.post(
    "/evaluate",
    response_model=ReportResponse,
    responses=_RESPONSES,
    summary="Run deterministic M3 rules and the quality gate",
    description=(
        "Run the deterministic M3 rule engine and quality gate. A gate FAIL is a "
        "successful business result returned with HTTP 200. "
        "Use ?format=markdown for a human-readable report."
    ),
)
async def evaluate_architecture(
    body: WorkspaceRequest,
    services: Annotated[RestServices, Depends(get_rest_services)],
    report_format: Annotated[ReportFormatQuery, Query(alias="format")] = "json",
) -> Response:
    """Delegate evaluation to the existing use case, then render the M3 report."""
    source = WorkspaceSource(path=body.workspace_path)
    evaluation = await services.evaluate_architecture.execute(source)
    text = services.report_service.render_evaluation(
        evaluation,
        source_path=body.workspace_path,
        report_format=_format(report_format),
    )
    return _success_response(text, _format(report_format))


@router.post(
    "/analyze",
    response_model=ReportResponse,
    responses=_RESPONSES,
    summary="Run M3 then optional M4 qualitative analysis",
    description=(
        "Evaluate once with M3, then optionally run M4 on that same evaluation. "
        "M4 never changes M3 results or the quality gate. "
        "Set enable_ai=false to skip M4 for this call. "
        "Use ?format=markdown for a human-readable report."
    ),
)
async def analyze_architecture(
    body: AnalyzeRequest,
    services: Annotated[RestServices, Depends(get_rest_services)],
    report_format: Annotated[ReportFormatQuery, Query(alias="format")] = "json",
) -> Response:
    """Evaluate once, analyze the same M3 report, then render both sections."""
    source = WorkspaceSource(path=body.workspace_path)
    evaluation = await services.evaluate_architecture.execute(source)
    analysis = await services.analyze_architecture.execute(
        evaluation,
        enabled=body.enable_ai,
    )
    text = services.report_service.render_analysis(
        evaluation,
        analysis,
        source_path=body.workspace_path,
        report_format=_format(report_format),
    )
    return _success_response(text, _format(report_format))
