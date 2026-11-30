"""Technical smoke check: load a workspace through the real use case."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from architecture_guardian.application.dto import LoadedArchitecture, WorkspaceSource
from architecture_guardian.application.exceptions import ArchitectureLoadError
from architecture_guardian.bootstrap import create_load_architecture
from architecture_guardian.infrastructure.config import Settings


def _summary(loaded: LoadedArchitecture) -> dict[str, Any]:
    model = loaded.workspace.model
    return {
        "workspace": {
            "id": loaded.workspace.id,
            "name": loaded.workspace.name,
            "description": loaded.workspace.description,
        },
        "structurizr_version": loaded.structurizr_version,
        "elements": len(model.elements),
        "element_types": sorted({element.type.value for element in model.elements}),
        "relationships": len(model.relationships),
        "views": [
            {"key": view.key, "name": view.name, "type": view.type.value} for view in model.views
        ],
        "diagnostics": [
            {
                "code": diagnostic.code.value,
                "severity": diagnostic.severity.value,
                "path": diagnostic.path,
            }
            for diagnostic in loaded.diagnostics
        ],
    }


async def _load(path: str) -> dict[str, Any]:
    settings = Settings()
    use_case = create_load_architecture(settings)
    loaded = await use_case.execute(WorkspaceSource(path=path))
    return _summary(loaded)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="Workspace path relative to GUARDIAN_WORKSPACE_ROOT")
    args = parser.parse_args()
    try:
        summary = asyncio.run(_load(args.path))
    except ArchitectureLoadError as exc:
        error = {"error": {"code": exc.code.value, "message": exc.message}}
        sys.stderr.write(json.dumps(error, ensure_ascii=False) + "\n")
        raise SystemExit(1) from exc
    sys.stdout.write(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
