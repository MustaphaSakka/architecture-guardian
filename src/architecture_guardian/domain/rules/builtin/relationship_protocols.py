"""API-001: container communications must use allowed protocols."""

from __future__ import annotations

from architecture_guardian.domain.model import ArchitectureModel
from architecture_guardian.domain.rules.builtin._helpers import (
    build_result,
    normalize_token,
    origin_context,
    relationship_finding,
    relationships_in_scope,
)
from architecture_guardian.domain.rules.definition import RuleDefinition
from architecture_guardian.domain.rules.enums import EvaluationStatus
from architecture_guardian.domain.rules.parameters import (
    element_type_tuple,
    relationship_scope,
    string_tuple,
    string_value,
)
from architecture_guardian.domain.rules.relationship_origin import classify_relationship
from architecture_guardian.domain.rules.results import RuleResult


class AllowedRelationshipProtocolsRule:
    """Check protocols on relationships between configured element types."""

    def __init__(self, definition: RuleDefinition) -> None:
        self._definition = definition

    @property
    def definition(self) -> RuleDefinition:
        return self._definition

    def evaluate(self, model: ArchitectureModel) -> RuleResult:
        parameters = self._definition.parameters
        source_types = element_type_tuple(parameters, "source_types")
        destination_types = element_type_tuple(parameters, "destination_types")
        allowed = string_tuple(parameters, "allowed_protocols")
        protocol_property = string_value(parameters, "protocol_property")
        scope = relationship_scope(parameters)

        candidates = []
        for relationship in relationships_in_scope(model, scope):
            source = model.element(relationship.source_id)
            destination = model.element(relationship.destination_id)
            if source.type in source_types and destination.type in destination_types:
                candidates.append((relationship, source, destination))

        if not candidates:
            return build_result(
                self._definition,
                EvaluationStatus.NOT_APPLICABLE,
                "No relationship matches the configured source and destination types.",
                context={"relationship_scope": scope.value},
            )

        allowed_normalized = {normalize_token(protocol) for protocol in allowed}
        missing = []
        unsupported = []
        for relationship, _source, _destination in candidates:
            raw_protocol = relationship.properties.get(protocol_property, "")
            if not raw_protocol.strip():
                raw_protocol = relationship.technology
            protocol = normalize_token(raw_protocol)
            origin = classify_relationship(model, relationship)
            if not protocol:
                missing.append(
                    relationship_finding(
                        relationship.id,
                        "Communication protocol is not declared.",
                        issue="missing_protocol",
                        **origin_context(origin),
                    )
                )
            elif protocol not in allowed_normalized:
                unsupported.append(
                    relationship_finding(
                        relationship.id,
                        "Communication protocol is not allowed.",
                        issue="unsupported_protocol",
                        protocol=protocol,
                        **origin_context(origin),
                    )
                )

        if unsupported:
            status = EvaluationStatus.FAIL
            message = f"{len(unsupported)} relationship(s) use an unsupported protocol."
        elif missing:
            status = EvaluationStatus.INCONCLUSIVE
            message = f"{len(missing)} relationship(s) do not declare a protocol."
        else:
            status = EvaluationStatus.PASS
            message = "All evaluated relationships use an allowed protocol."

        return build_result(
            self._definition,
            status,
            message,
            findings=tuple(missing + unsupported),
            context={
                "evaluated_relationships": len(candidates),
                "relationship_scope": scope.value,
            },
        )
