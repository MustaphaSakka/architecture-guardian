"""Bootstrap package: dependency assembly and application entry points."""

from architecture_guardian.bootstrap.ai import (
    create_analysis_provider,
    create_analyze_architecture,
)
from architecture_guardian.bootstrap.app import create_application
from architecture_guardian.bootstrap.architecture import (
    create_architecture_loader,
    create_load_architecture,
)
from architecture_guardian.bootstrap.observability import (
    create_langfuse_client,
    create_observability,
)
from architecture_guardian.bootstrap.reporting import create_report_service
from architecture_guardian.bootstrap.rules import (
    create_evaluate_architecture,
    create_rule_catalog_loader,
)

__all__ = [
    "create_analysis_provider",
    "create_analyze_architecture",
    "create_application",
    "create_architecture_loader",
    "create_evaluate_architecture",
    "create_langfuse_client",
    "create_load_architecture",
    "create_observability",
    "create_report_service",
    "create_rule_catalog_loader",
]
