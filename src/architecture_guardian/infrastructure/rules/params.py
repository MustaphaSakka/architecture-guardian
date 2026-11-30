"""Strict parameter schemas for built-in rule types."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from architecture_guardian.domain.model import ElementType, ViewType
from architecture_guardian.domain.rules.relationship_origin import RelationshipScope

NonEmptyStr = Annotated[str, Field(min_length=1)]


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AuthenticationParams(_StrictParams):
    api_tags: list[NonEmptyStr] = Field(default_factory=lambda: ["api"], min_length=1)
    authentication_property: NonEmptyStr = "security.authentication"
    accepted_mechanisms: list[NonEmptyStr] = Field(default_factory=list)


class DatabaseTechnologyParams(_StrictParams):
    database_tags: list[NonEmptyStr] = Field(default_factory=lambda: ["database"], min_length=1)
    allowed_technologies: list[NonEmptyStr] = Field(
        default_factory=lambda: ["PostgreSQL", "MariaDB"], min_length=1
    )


class RelationshipProtocolParams(_StrictParams):
    source_types: list[ElementType] = Field(
        default_factory=lambda: [ElementType.CONTAINER], min_length=1
    )
    destination_types: list[ElementType] = Field(
        default_factory=lambda: [ElementType.CONTAINER], min_length=1
    )
    allowed_protocols: list[NonEmptyStr] = Field(
        default_factory=lambda: ["HTTPS", "GRPC", "AMQP", "JDBC"], min_length=1
    )
    protocol_property: NonEmptyStr = "protocol"
    relationship_scope: RelationshipScope = RelationshipScope.EXPLICIT


class RequiredViewsParams(_StrictParams):
    required_views: list[ViewType] = Field(
        default_factory=lambda: [ViewType.SYSTEM_CONTEXT, ViewType.CONTAINER],
        min_length=1,
    )


class ForbiddenSelector(_StrictParams):
    tags: list[NonEmptyStr] = Field(default_factory=list)
    names: list[NonEmptyStr] = Field(default_factory=list)

    @model_validator(mode="after")
    def _validate_selector(self) -> ForbiddenSelector:
        if not self.tags and not self.names:
            raise ValueError("selector must define tags or names")
        return self


class ForbiddenDependencyItem(_StrictParams):
    source: ForbiddenSelector
    destination: ForbiddenSelector
    reason: str = ""


class ForbiddenDependenciesParams(_StrictParams):
    forbidden: list[ForbiddenDependencyItem] = Field(min_length=1)
    relationship_scope: RelationshipScope = RelationshipScope.EXPLICIT


class ArchitectureIdParams(_StrictParams):
    include_elements: bool = True
    include_relationships: bool = True
    relationship_scope: RelationshipScope = RelationshipScope.EXPLICIT


class DescriptionsParams(_StrictParams):
    element_types: list[ElementType] = Field(
        default_factory=lambda: [
            ElementType.PERSON,
            ElementType.SOFTWARE_SYSTEM,
            ElementType.CONTAINER,
            ElementType.COMPONENT,
        ],
        min_length=1,
    )
    include_relationships: bool = True
    relationship_scope: RelationshipScope = RelationshipScope.EXPLICIT


class TechnologyParams(_StrictParams):
    element_types: list[ElementType] = Field(
        default_factory=lambda: [ElementType.CONTAINER, ElementType.COMPONENT],
        min_length=1,
    )
