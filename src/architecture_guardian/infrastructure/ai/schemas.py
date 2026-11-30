"""Strict Pydantic schema for the provider's JSON response.

The schema is intentionally separate from the domain model: the provider is an
untrusted boundary. Unknown fields are rejected, string sizes are bounded, and
the application recomputes grounding flags.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from architecture_guardian.domain.analysis import (
    AnalysisSource,
    OverallAssessment,
    RiskSeverity,
)

Identifier = Annotated[str, Field(min_length=1, max_length=100)]
Text = Annotated[str, Field(min_length=1, max_length=5_000)]
ShortText = Annotated[str, Field(min_length=1, max_length=2_000)]
Title = Annotated[str, Field(min_length=1, max_length=300)]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceSchema(_StrictModel):
    source: AnalysisSource
    description: ShortText
    element_id: Identifier | None = None
    relationship_id: Identifier | None = None
    rule_id: Identifier | None = None


class RiskSchema(_StrictModel):
    id: Identifier
    title: Title
    description: Text
    severity: RiskSeverity
    confidence: float = Field(ge=0.0, le=1.0)
    recommendation: Text
    affected_element_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    affected_relationship_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    related_rule_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    evidence: list[EvidenceSchema] = Field(min_length=1, max_length=50)


class RecommendationSchema(_StrictModel):
    id: Identifier
    title: Title
    description: Text
    priority: RiskSeverity
    related_risk_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    related_rule_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    affected_element_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    affected_relationship_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    evidence: list[EvidenceSchema] = Field(default_factory=list, max_length=50)


class ObservationSchema(_StrictModel):
    id: Identifier
    text: Text
    source: AnalysisSource
    element_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    relationship_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    rule_ids: list[Identifier] = Field(default_factory=list, max_length=100)


class HypothesisSchema(_StrictModel):
    id: Identifier
    text: Text
    rationale: Text
    element_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    relationship_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    rule_ids: list[Identifier] = Field(default_factory=list, max_length=100)


class MissingInformationSchema(_StrictModel):
    id: Identifier
    description: Text
    impact: ShortText
    element_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    relationship_ids: list[Identifier] = Field(default_factory=list, max_length=100)
    rule_ids: list[Identifier] = Field(default_factory=list, max_length=100)


class AnalysisResponseSchema(_StrictModel):
    summary: Text
    overall_assessment: OverallAssessment
    risks: list[RiskSchema] = Field(default_factory=list, max_length=100)
    recommendations: list[RecommendationSchema] = Field(default_factory=list, max_length=100)
    observations: list[ObservationSchema] = Field(default_factory=list, max_length=100)
    hypotheses: list[HypothesisSchema] = Field(default_factory=list, max_length=100)
    missing_information: list[MissingInformationSchema] = Field(
        default_factory=list,
        max_length=100,
    )
