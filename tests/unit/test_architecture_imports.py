"""Static checks for the hexagonal dependency direction."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

_SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "architecture_guardian"

_FORBIDDEN_IMPORTS: dict[str, set[str]] = {
    "domain": {
        "architecture_guardian.application",
        "architecture_guardian.evaluation",
        "architecture_guardian.infrastructure",
        "architecture_guardian.interfaces",
        "architecture_guardian.bootstrap",
        "anthropic",
        "fastapi",
        "httpx",
        "httpx2",
        "langfuse",
        "mcp",
        "mcp_types",
        "openai",
        "opentelemetry",
        "pydantic",
        "pydantic_settings",
        "starlette",
        "uvicorn",
        "yaml",
    },
    "application": {
        "architecture_guardian.evaluation",
        "architecture_guardian.infrastructure",
        "architecture_guardian.interfaces",
        "architecture_guardian.bootstrap",
        "anthropic",
        "fastapi",
        "httpx",
        "httpx2",
        "langfuse",
        "mcp",
        "mcp_types",
        "openai",
        "opentelemetry",
        "yaml",
    },
    "interfaces": {
        "architecture_guardian.bootstrap",
        "architecture_guardian.evaluation",
        "architecture_guardian.infrastructure",
        "langfuse",
        "opentelemetry",
    },
    "infrastructure": {
        "architecture_guardian.bootstrap",
        "architecture_guardian.evaluation",
        "architecture_guardian.interfaces",
    },
}


def _module_name(path: Path) -> str:
    relative = path.relative_to(_SRC_ROOT).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(["architecture_guardian", *parts])


def _resolve_import_from(path: Path, node: ast.ImportFrom) -> str | None:
    if node.level == 0:
        return node.module

    package_parts = _module_name(path).split(".")[:-1]
    keep = len(package_parts) - (node.level - 1)
    base_parts = package_parts[:keep]
    if node.module:
        return ".".join([*base_parts, node.module])
    return ".".join(base_parts)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = _resolve_import_from(path, node)
            if module:
                modules.add(module)
    return modules


def test_layer_import_rules() -> None:
    violations: list[str] = []

    for layer, forbidden_modules in _FORBIDDEN_IMPORTS.items():
        for path in sorted((_SRC_ROOT / layer).rglob("*.py")):
            for module in _imported_modules(path):
                for forbidden in forbidden_modules:
                    if module == forbidden or module.startswith(f"{forbidden}."):
                        violations.append(f"{path.relative_to(_SRC_ROOT)} imports {module}")

    if violations:
        pytest.fail("Dependency rule violations:\n" + "\n".join(violations))


def test_evaluation_does_not_import_interfaces() -> None:
    violations: list[str] = []
    for path in sorted((_SRC_ROOT / "evaluation").rglob("*.py")):
        for module in _imported_modules(path):
            if module == "architecture_guardian.interfaces" or module.startswith(
                "architecture_guardian.interfaces."
            ):
                violations.append(f"{path.relative_to(_SRC_ROOT)} imports {module}")
    if violations:
        pytest.fail("Evaluation interface imports:\n" + "\n".join(violations))
