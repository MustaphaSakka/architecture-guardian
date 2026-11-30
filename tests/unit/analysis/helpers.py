"""Fixtures and builders for analysis tests."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel, ElementType, Workspace
from architecture_guardian.domain.rules.enums import (
    EvaluationStatus,
    FindingSubject,
    GateStatus,
    Severity,
)
from architecture_guardian.domain.rules.quality_gate import QualityGateResult
from architecture_guardian.domain.rules.report import (
    EvaluationReport,
    EvaluationSummary,
    compute_global_status,
)
from architecture_guardian.domain.rules.results import Finding, RuleResult
from tests.unit.rules.helpers import element, model, relationship


def analysis_model() -> ArchitectureModel:
    """A small model with explicit and implied relationships and sensitive properties."""
    user = element("user", ElementType.PERSON, "Utilisateur")
    system = element("sys", ElementType.SOFTWARE_SYSTEM, "Systeme")
    api = element(
        "api",
        ElementType.CONTAINER,
        "API",
        parent_id="sys",
        technology="Python",
        properties={
            "owner": "team-a",
            "password": "do-not-send",
            "connection_string": "postgresql://user:secret@db/app",
            "long_note": "x" * 1_000,
        },
        tags=("service",),
    )
    database = element(
        "db",
        ElementType.CONTAINER,
        "Base de donnees",
        parent_id="sys",
        technology="PostgreSQL",
    )
    explicit = relationship(
        "rel-api-db",
        "api",
        "db",
        description="Lit et ecrit",
        technology="JDBC",
    )
    implied = relationship(
        "rel-user-api",
        "user",
        "api",
        description="Utilise",
        linked_relationship_id="rel-api-db",
    )
    return model(
        elements=(user, system, api, database),
        relationships=(explicit, implied),
    )


def rule_result(
    rule_id: str = "SEC-001",
    *,
    status: EvaluationStatus = EvaluationStatus.FAIL,
    severity: Severity = Severity.HIGH,
    element_ids: tuple[str, ...] = ("api",),
    relationship_ids: tuple[str, ...] = (),
) -> RuleResult:
    findings = tuple(
        Finding(
            subject=FindingSubject.ELEMENT,
            subject_id=element_id,
            message=f"Element {element_id} violates {rule_id}",
        )
        for element_id in element_ids
    ) + tuple(
        Finding(
            subject=FindingSubject.RELATIONSHIP,
            subject_id=relationship_id,
            message=f"Relationship {relationship_id} violates {rule_id}",
        )
        for relationship_id in relationship_ids
    )
    return RuleResult(
        rule_id=rule_id,
        rule_name=f"Rule {rule_id}",
        rule_version="1.0.0",
        status=status,
        severity=severity,
        message=f"Rule {rule_id} message",
        description=f"Rule {rule_id} description",
        recommendation=f"Rule {rule_id} recommendation",
        findings=findings,
    )


def evaluation_report(
    results: tuple[RuleResult, ...] | None = None,
    *,
    gate_status: GateStatus = GateStatus.PASS,
) -> EvaluationReport:
    resolved_results = (
        results
        if results is not None
        else (
            rule_result("SEC-001", status=EvaluationStatus.FAIL, severity=Severity.HIGH),
            rule_result(
                "DB-001",
                status=EvaluationStatus.PASS,
                severity=Severity.MEDIUM,
                element_ids=("db",),
            ),
            rule_result(
                "DOC-001",
                status=EvaluationStatus.INCONCLUSIVE,
                severity=Severity.LOW,
                element_ids=("sys",),
            ),
        )
    )
    return EvaluationReport(
        workspace=Workspace(
            id="w1",
            name="Workspace de test",
            description="Workspace de demonstration",
            model=analysis_model(),
        ),
        diagnostics=(),
        results=resolved_results,
        summary=EvaluationSummary.from_results(resolved_results),
        quality_gate=QualityGateResult(
            status=gate_status,
            blocking_severities=frozenset({Severity.CRITICAL}),
            blocking_rule_ids=(),
            fail_on_inconclusive=False,
            reason="Test gate",
        ),
        global_status=compute_global_status(resolved_results),
        structurizr_version="2026.09.19",
    )
