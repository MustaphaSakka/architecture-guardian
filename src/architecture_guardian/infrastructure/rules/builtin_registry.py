"""Registration of all built-in rule evaluators."""

from __future__ import annotations

from architecture_guardian.domain.rules.builtin.architecture_ids import (
    ArchitectureIdsPresentRule,
)
from architecture_guardian.domain.rules.builtin.authentication import (
    AuthenticationDeclaredRule,
)
from architecture_guardian.domain.rules.builtin.database_technology import (
    AllowedDatabaseTechnologyRule,
)
from architecture_guardian.domain.rules.builtin.descriptions import (
    DescriptionsPresentRule,
)
from architecture_guardian.domain.rules.builtin.forbidden_dependencies import (
    ForbiddenDependenciesRule,
)
from architecture_guardian.domain.rules.builtin.relationship_protocols import (
    AllowedRelationshipProtocolsRule,
)
from architecture_guardian.domain.rules.builtin.required_views import RequiredViewsRule
from architecture_guardian.domain.rules.builtin.technologies import (
    TechnologiesPresentRule,
)
from architecture_guardian.infrastructure.rules.params import (
    ArchitectureIdParams,
    AuthenticationParams,
    DatabaseTechnologyParams,
    DescriptionsParams,
    ForbiddenDependenciesParams,
    RelationshipProtocolParams,
    RequiredViewsParams,
    TechnologyParams,
)
from architecture_guardian.infrastructure.rules.registry import RuleRegistry


def create_builtin_rule_registry() -> RuleRegistry:
    """Create a registry containing all built-in evaluator types."""
    registry = RuleRegistry()
    registry.register(
        "authentication_declared",
        AuthenticationParams,
        AuthenticationDeclaredRule,
    )
    registry.register(
        "allowed_database_technology",
        DatabaseTechnologyParams,
        AllowedDatabaseTechnologyRule,
    )
    registry.register(
        "allowed_relationship_protocols",
        RelationshipProtocolParams,
        AllowedRelationshipProtocolsRule,
    )
    registry.register(
        "required_views",
        RequiredViewsParams,
        RequiredViewsRule,
    )
    registry.register(
        "forbidden_dependencies",
        ForbiddenDependenciesParams,
        ForbiddenDependenciesRule,
    )
    registry.register(
        "architecture_ids_present",
        ArchitectureIdParams,
        ArchitectureIdsPresentRule,
    )
    registry.register(
        "descriptions_present",
        DescriptionsParams,
        DescriptionsPresentRule,
    )
    registry.register(
        "technologies_present",
        TechnologyParams,
        TechnologiesPresentRule,
    )
    return registry
