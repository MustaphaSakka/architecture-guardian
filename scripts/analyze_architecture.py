"""Load with M2, evaluate with M3, then run the optional M4 qualitative analysis."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from report_serialization import analysis_report_payload, evaluation_report_payload

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError, RuleCatalogError
from architecture_guardian.bootstrap import (
    create_analyze_architecture,
    create_evaluate_architecture,
)
from architecture_guardian.infrastructure.config import Settings


async def _analyze(path: str, *, mock: bool) -> dict[str, Any]:
    settings = Settings()
    if mock:
        settings = settings.model_copy(
            update={"ai_enabled": True, "ai_provider": "mock"},
        )

    evaluation_use_case = create_evaluate_architecture(settings)
    analysis_use_case = create_analyze_architecture(settings)

    evaluation = await evaluation_use_case.execute(WorkspaceSource(path=path))
    m3_before = evaluation_report_payload(evaluation)
    gate_before = evaluation.quality_gate.status.value

    analysis = await analysis_use_case.execute(evaluation)

    m3_after = evaluation_report_payload(evaluation)
    gate_after = evaluation.quality_gate.status.value
    return {
        "m3": m3_after,
        "m4": analysis_report_payload(analysis),
        "invariants": {
            "m3_report_unchanged": m3_before == m3_after,
            "quality_gate_unchanged": gate_before == gate_after,
            "m3_global_status": evaluation.global_status.value,
            "m3_quality_gate": gate_after,
            "m4_status": analysis.status.value,
            "m4_error_code": (
                analysis.error_code.value if analysis.error_code is not None else None
            ),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Workspace path relative to GUARDIAN_WORKSPACE_ROOT")
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Force the deterministic mock provider (no key and no network).",
    )
    args = parser.parse_args()
    try:
        payload = asyncio.run(_analyze(args.path, mock=args.mock))
    except (ArchitectureLoadError, RuleCatalogError) as exc:
        error = {"error": {"code": exc.code.value, "message": exc.message}}
        sys.stderr.write(json.dumps(error, ensure_ascii=False) + "\n")
        raise SystemExit(1) from exc

    sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    invariants = payload["invariants"]
    sys.stderr.write(
        "M3 gate={gate} global={global_status}; M4 status={m4_status} risks={risks} "
        "recommendations={recommendations}; M3 unchanged={unchanged}\n".format(
            gate=invariants["m3_quality_gate"],
            global_status=invariants["m3_global_status"],
            m4_status=invariants["m4_status"],
            risks=len(payload["m4"]["risks"]),
            recommendations=len(payload["m4"]["recommendations"]),
            unchanged=invariants["m3_report_unchanged"],
        )
    )
    if payload["m3"]["quality_gate"]["status"] == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
