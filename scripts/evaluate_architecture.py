"""Evaluate a workspace with the deterministic YAML rule catalog."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from report_serialization import evaluation_report_payload

from architecture_guardian.application.dto import WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError, RuleCatalogError
from architecture_guardian.bootstrap import create_evaluate_architecture
from architecture_guardian.infrastructure.config import Settings


async def _evaluate(path: str) -> dict[str, Any]:
    settings = Settings()
    use_case = create_evaluate_architecture(settings)
    report = await use_case.execute(WorkspaceSource(path=path))
    return evaluation_report_payload(report)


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
