"""Evaluate a workspace with the deterministic YAML rule catalog."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError, RuleCatalogError
from architecture_guardian.bootstrap import create_evaluate_architecture
from architecture_guardian.domain.rules.report import EvaluationReport
from architecture_guardian.infrastructure.config import Settings


def _summary(report: EvaluationReport) -> dict[str, Any]:
    summary = report.summary
    quality_gate = report.quality_gate
    return {
        "workspace": {
            "id": report.workspace.id,
            "name": report.workspace.name,
            "description": report.workspace.description,
        },
        "structurizr_version": report.structurizr_version,
        "global_status": report.global_status.value,
        "disabled_rule_ids": list(report.disabled_rule_ids),
        "summary": {
            "rules_evaluated": summary.rules_evaluated,
            "passed": summary.passed,
            "failed": summary.failed,
            "inconclusive": summary.inconclusive,
            "not_applicable": summary.not_applicable,
            "errors": summary.errors,
            "violations_by_severity": {
                severity.value: count for severity, count in summary.violations_by_severity.items()
            },
        },
        "quality_gate": {
            "status": quality_gate.status.value,
            "blocking_severities": sorted(
                severity.value for severity in quality_gate.blocking_severities
            ),
            "blocking_rule_ids": list(quality_gate.blocking_rule_ids),
            "fail_on_inconclusive": quality_gate.fail_on_inconclusive,
            "reason": quality_gate.reason,
        },
        "mapping_diagnostics": [
            {
                "code": diagnostic.code.value,
                "severity": diagnostic.severity.value,
                "message": diagnostic.message,
                "path": diagnostic.path,
            }
            for diagnostic in report.diagnostics
        ],
        "results": [
            {
                "rule_id": result.rule_id,
                "rule_name": result.rule_name,
                "rule_version": result.rule_version,
                "status": result.status.value,
                "severity": result.severity.value,
                "message": result.message,
                "description": result.description,
                "recommendation": result.recommendation,
                "element_ids": list(result.element_ids),
                "relationship_ids": list(result.relationship_ids),
                "context": dict(result.context),
                "findings": [
                    {
                        "subject": finding.subject.value,
                        "subject_id": finding.subject_id,
                        "message": finding.message,
                        "context": dict(finding.context),
                    }
                    for finding in result.findings
                ],
            }
            for result in report.results
        ],
    }


async def _evaluate(path: str) -> dict[str, Any]:
    settings = Settings()
    use_case = create_evaluate_architecture(settings)
    report = await use_case.execute(WorkspaceSource(path=path))
    return _summary(report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Workspace path relative to GUARDIAN_WORKSPACE_ROOT")
    args = parser.parse_args()
    try:
        payload = asyncio.run(_evaluate(args.path))
    except (ArchitectureLoadError, RuleCatalogError) as exc:
        error = {"error": {"code": exc.code.value, "message": exc.message}}
        sys.stderr.write(json.dumps(error, ensure_ascii=False) + "\n")
        raise SystemExit(1) from exc
    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    if payload["quality_gate"]["status"] == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
