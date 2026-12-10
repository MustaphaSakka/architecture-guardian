"""Deterministic matching and metrics for M4 evaluation cases."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from architecture_guardian.evaluation.models import (
    ActualRisk,
    CaseResult,
    CaseStatus,
    DatasetCase,
    ExpectedRisk,
)

_MATCH_THRESHOLD = 0.35

_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "direct_database_access": (
        "database",
        "base de donnees",
        "acces direct",
        "sql",
        "persistance directe",
    ),
    "missing_api_layer": (
        "api",
        "couche api",
        "api layer",
        "acces direct",
        "client",
    ),
    "circular_dependency": (
        "circulaire",
        "cycle",
        "circular",
        "dependance mutuelle",
    ),
    "multiple_responsibilities": (
        "responsabilites",
        "concentration",
        "cohesion",
        "service core",
        "plusieurs domaines",
    ),
    "missing_authentication": (
        "authentification",
        "auth",
        "securite",
        "security",
        "acces non authentifie",
    ),
    "excessive_synchronous_dependencies": (
        "synchrone",
        "synchronous",
        "chaine",
        "latence",
        "appels en cascade",
    ),
    "well_decoupled_architecture": (
        "decouplage",
        "decoupled",
        "separation",
    ),
    "single_point_of_failure": (
        "point unique",
        "single point",
        "defaillance",
        "redondance",
        "disponibilite",
    ),
    "external_single_dependency": (
        "fournisseur",
        "externe",
        "external",
        "dependance unique",
        "resilience",
    ),
    "undocumented_relationship": (
        "documentation",
        "documente",
        "relation",
        "protocole",
        "undocumented",
    ),
}
_STOPWORDS = frozenset(
    {
        "a",
        "au",
        "aux",
        "avec",
        "ce",
        "ces",
        "dans",
        "de",
        "des",
        "du",
        "en",
        "et",
        "les",
        "le",
        "la",
        "un",
        "une",
        "pour",
        "par",
        "sur",
        "the",
        "and",
        "of",
        "to",
        "in",
        "is",
    }
)


@dataclass(frozen=True, slots=True)
class MetricValue:
    name: str
    value: float
    comment: str
    metadata: Mapping[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class MatchedPair:
    expected: ExpectedRisk
    actual: ActualRisk
    score: float


@dataclass(frozen=True, slots=True)
class CaseMetrics:
    status: CaseStatus
    expected_count: int
    actual_count: int
    matched_count: int
    severity_correct: int
    grounded_matched: int
    false_discovery_count: int
    recommendation_score_sum: float = 0.0
    recommendation_scored_count: int = 0
    recommendation_justifications: tuple[str, ...] = ()

    @property
    def completed(self) -> bool:
        return self.status is CaseStatus.COMPLETED

    @property
    def recommendation_quality(self) -> float | None:
        if self.recommendation_scored_count <= 0:
            return None
        return self.recommendation_score_sum / self.recommendation_scored_count

    def item_metrics(self, *, judge_model: str | None = None) -> tuple[MetricValue, ...]:
        metadata = {
            "expected_risk_count": self.expected_count,
            "actual_risk_count": self.actual_count,
            "matched_risk_count": self.matched_count,
        }
        metrics = [
            MetricValue(
                name="case_completed",
                value=1.0 if self.completed else 0.0,
                comment="Case completed" if self.completed else f"Case status: {self.status.value}",
                metadata=metadata,
            )
        ]
        if self.completed and self.expected_count > 0:
            metrics.append(
                MetricValue(
                    name="risk_detection_rate",
                    value=self.matched_count / self.expected_count,
                    comment=(
                        f"{self.matched_count} matched expected risk(s) "
                        f"out of {self.expected_count}"
                    ),
                    metadata=metadata,
                )
            )
        if self.completed and self.matched_count > 0:
            metrics.append(
                MetricValue(
                    name="severity_accuracy",
                    value=self.severity_correct / self.matched_count,
                    comment=(
                        f"{self.severity_correct} correct severity match(es) "
                        f"out of {self.matched_count}"
                    ),
                    metadata=metadata,
                )
            )
            metrics.append(
                MetricValue(
                    name="evidence_grounding",
                    value=self.grounded_matched / self.matched_count,
                    comment=(
                        f"{self.grounded_matched} grounded matched risk(s) "
                        f"out of {self.matched_count}"
                    ),
                    metadata=metadata,
                )
            )
        if self.completed and self.actual_count > 0:
            metrics.append(
                MetricValue(
                    name="false_discovery_rate",
                    value=self.false_discovery_count / self.actual_count,
                    comment=(
                        f"{self.false_discovery_count} unmatched produced risk(s) "
                        f"out of {self.actual_count}"
                    ),
                    metadata=metadata,
                )
            )
        quality = self.recommendation_quality
        if quality is not None:
            metrics.append(
                MetricValue(
                    name="recommendation_quality",
                    value=quality,
                    comment=(
                        f"Average judge score {quality:.2f}/5 over "
                        f"{self.recommendation_scored_count} matched risk(s)"
                    ),
                    metadata={
                        **metadata,
                        "judge_model": judge_model,
                        "scored_count": self.recommendation_scored_count,
                        "justifications": list(self.recommendation_justifications),
                    },
                )
            )
        return tuple(metrics)


@dataclass(frozen=True, slots=True)
class RunMetrics:
    total_cases: int
    completed_cases: int
    expected_count: int
    actual_count: int
    matched_count: int
    severity_correct: int
    grounded_matched: int
    false_discovery_count: int
    recommendation_score_sum: float = 0.0
    recommendation_scored_count: int = 0

    @property
    def completion_rate(self) -> float | None:
        return self.completed_cases / self.total_cases if self.total_cases > 0 else None

    @property
    def risk_detection_rate(self) -> float | None:
        return self.matched_count / self.expected_count if self.expected_count > 0 else None

    @property
    def severity_accuracy(self) -> float | None:
        return self.severity_correct / self.matched_count if self.matched_count > 0 else None

    @property
    def evidence_grounding(self) -> float | None:
        return self.grounded_matched / self.matched_count if self.matched_count > 0 else None

    @property
    def false_discovery_rate(self) -> float | None:
        return self.false_discovery_count / self.actual_count if self.actual_count > 0 else None

    @property
    def recommendation_quality(self) -> float | None:
        if self.recommendation_scored_count <= 0:
            return None
        return self.recommendation_score_sum / self.recommendation_scored_count

    def metric_values(self) -> tuple[MetricValue, ...]:
        metadata = {
            "total_cases": self.total_cases,
            "completed_cases": self.completed_cases,
            "expected_risk_count": self.expected_count,
            "actual_risk_count": self.actual_count,
            "matched_risk_count": self.matched_count,
        }
        values: list[MetricValue] = []
        completion = self.completion_rate
        if completion is not None:
            values.append(
                MetricValue(
                    name="completion_rate",
                    value=completion,
                    comment=(f"{self.completed_cases} completed case(s) out of {self.total_cases}"),
                    metadata=metadata,
                )
            )
            values.append(
                MetricValue(
                    name="failed_cases",
                    value=float(self.total_cases - self.completed_cases),
                    comment=(
                        f"{self.total_cases - self.completed_cases} failed or invalid case(s)"
                    ),
                    metadata=metadata,
                )
            )
        detection = self.risk_detection_rate
        if detection is not None:
            values.append(
                MetricValue(
                    name="risk_detection_rate",
                    value=detection,
                    comment=(
                        f"{self.matched_count} matched expected risk(s) "
                        f"out of {self.expected_count}"
                    ),
                    metadata=metadata,
                )
            )
        severity = self.severity_accuracy
        if severity is not None:
            values.append(
                MetricValue(
                    name="severity_accuracy",
                    value=severity,
                    comment=(
                        f"{self.severity_correct} correct severity match(es) "
                        f"out of {self.matched_count}"
                    ),
                    metadata=metadata,
                )
            )
        grounding = self.evidence_grounding
        if grounding is not None:
            values.append(
                MetricValue(
                    name="evidence_grounding",
                    value=grounding,
                    comment=(
                        f"{self.grounded_matched} grounded matched risk(s) "
                        f"out of {self.matched_count}"
                    ),
                    metadata=metadata,
                )
            )
        false_discovery = self.false_discovery_rate
        if false_discovery is not None:
            values.append(
                MetricValue(
                    name="false_discovery_rate",
                    value=false_discovery,
                    comment=(
                        f"{self.false_discovery_count} unmatched produced risk(s) "
                        f"out of {self.actual_count}"
                    ),
                    metadata=metadata,
                )
            )
        quality = self.recommendation_quality
        if quality is not None:
            values.append(
                MetricValue(
                    name="recommendation_quality",
                    value=quality,
                    comment=(
                        f"Average judge score {quality:.2f}/5 over "
                        f"{self.recommendation_scored_count} matched risk(s)"
                    ),
                    metadata=metadata,
                )
            )
        return tuple(values)


def match_case(case: DatasetCase, result: CaseResult) -> tuple[MatchedPair, ...]:
    """Match expected risks to actual risks without using an LLM."""
    if result.status is not CaseStatus.COMPLETED or result.analysis is None:
        return ()
    expected = case.expected.expected_risks
    actual = result.analysis.risks
    candidates: list[tuple[float, int, int]] = []
    for expected_index, expected_risk in enumerate(expected):
        for actual_index, actual_risk in enumerate(actual):
            score = _match_score(case, expected_risk, actual_risk)
            if score >= _MATCH_THRESHOLD:
                candidates.append((score, expected_index, actual_index))
    candidates.sort(reverse=True)
    used_expected: set[int] = set()
    used_actual: set[int] = set()
    pairs: list[MatchedPair] = []
    for score, expected_index, actual_index in candidates:
        if expected_index in used_expected or actual_index in used_actual:
            continue
        used_expected.add(expected_index)
        used_actual.add(actual_index)
        pairs.append(
            MatchedPair(
                expected=expected[expected_index],
                actual=actual[actual_index],
                score=score,
            )
        )
    return tuple(pairs)


def score_case(
    case: DatasetCase,
    result: CaseResult,
    pairs: Sequence[MatchedPair],
    *,
    judge_scores: Sequence[tuple[float, str]] = (),
) -> CaseMetrics:
    actual_risks = result.analysis.risks if result.analysis is not None else ()
    expected_count = len(case.expected.expected_risks)
    actual_count = len(actual_risks)
    severity_correct = sum(
        1
        for pair in pairs
        if _expected_severity(case, pair.expected) == pair.actual.severity.upper()
    )
    grounded_matched = sum(1 for pair in pairs if _is_grounded(pair.actual))
    false_discovery_count = max(0, actual_count - len(pairs))
    scored = [
        (score, justification) for score, justification in judge_scores if 1.0 <= score <= 5.0
    ][: len(pairs)]
    return CaseMetrics(
        status=result.status,
        expected_count=expected_count,
        actual_count=actual_count,
        matched_count=len(pairs),
        severity_correct=severity_correct,
        grounded_matched=grounded_matched,
        false_discovery_count=false_discovery_count,
        recommendation_score_sum=sum(score for score, _ in scored),
        recommendation_scored_count=len(scored),
        recommendation_justifications=tuple(justification for _, justification in scored),
    )


def aggregate_metrics(metrics: Sequence[CaseMetrics]) -> RunMetrics:
    completed = [metric for metric in metrics if metric.completed]
    return RunMetrics(
        total_cases=len(metrics),
        completed_cases=len(completed),
        expected_count=sum(metric.expected_count for metric in completed),
        actual_count=sum(metric.actual_count for metric in completed),
        matched_count=sum(metric.matched_count for metric in completed),
        severity_correct=sum(metric.severity_correct for metric in completed),
        grounded_matched=sum(metric.grounded_matched for metric in completed),
        false_discovery_count=sum(metric.false_discovery_count for metric in completed),
        recommendation_score_sum=sum(metric.recommendation_score_sum for metric in completed),
        recommendation_scored_count=sum(metric.recommendation_scored_count for metric in completed),
    )


def _match_score(
    case: DatasetCase,
    expected: ExpectedRisk,
    actual: ActualRisk,
) -> float:
    expected_title = _tokens(expected.title)
    actual_text = _normalize(
        " ".join(
            [
                actual.title,
                actual.description,
                actual.recommendation,
                *[evidence.description for evidence in actual.evidence],
            ]
        )
    )
    actual_tokens = _tokens(actual_text)
    title_recall = (
        len(expected_title & actual_tokens) / len(expected_title) if expected_title else 0.0
    )
    category_hit = _category_hit(case, expected, actual_text)
    evidence_hit = _evidence_hit(case, expected, actual)
    return 0.6 * title_recall + 0.2 * category_hit + 0.2 * evidence_hit


def _category_hit(case: DatasetCase, expected: ExpectedRisk, actual_text: str) -> float:
    keywords: set[str] = set()
    for category in (expected.category, case.metadata.category, case.payload.scenario):
        normalized_category = _normalize(category)
        if not normalized_category:
            continue
        for key in {
            normalized_category,
            normalized_category.replace(" ", "_"),
        }:
            keywords.update(_CATEGORY_KEYWORDS.get(key, ()))
        keywords.update(token for token in normalized_category.split() if token not in _STOPWORDS)
    return 1.0 if any(keyword in actual_text for keyword in keywords) else 0.0


def _evidence_hit(case: DatasetCase, expected: ExpectedRisk, actual: ActualRisk) -> float:
    expected_text = _normalize(expected.evidence)
    element_ids = {element.id for element in case.payload.architecture.elements}
    expected_elements = {
        element_id for element_id in element_ids if element_id.lower() in expected_text
    }
    actual_elements = set(actual.affected_element_ids)
    if expected_elements & actual_elements:
        return 1.0

    relationship_map = {
        f"rel-{index:02d}": (relationship.source, relationship.destination)
        for index, relationship in enumerate(
            case.payload.architecture.relationships,
            start=1,
        )
    }
    expected_pairs = {
        pair
        for pair in relationship_map.values()
        if pair[0].lower() in expected_text and pair[1].lower() in expected_text
    }
    actual_pairs = {
        relationship_map[relationship_id]
        for relationship_id in actual.affected_relationship_ids
        if relationship_id in relationship_map
    }
    if expected_pairs & actual_pairs:
        return 1.0

    actual_evidence_text = _normalize(
        " ".join(evidence.description for evidence in actual.evidence)
    )
    expected_evidence_tokens = _tokens(expected_text)
    actual_evidence_tokens = _tokens(actual_evidence_text)
    if expected_evidence_tokens and actual_evidence_tokens:
        overlap = len(expected_evidence_tokens & actual_evidence_tokens) / len(
            expected_evidence_tokens
        )
        if overlap >= 0.3:
            return 1.0
    return 0.0


def _expected_severity(case: DatasetCase, expected: ExpectedRisk) -> str:
    severity = expected.severity.strip().upper()
    if severity:
        return severity
    return case.expected.expected_severity.strip().upper()


def _is_grounded(risk: ActualRisk) -> bool:
    if not risk.grounded:
        return False
    return bool(
        risk.affected_element_ids
        or risk.affected_relationship_ids
        or any(
            evidence.element_id or evidence.relationship_id or evidence.rule_id
            for evidence in risk.evidence
        )
    )


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    return re.sub(r"[^a-z0-9]+", " ", without_accents.lower()).strip()


def _tokens(value: str) -> set[str]:
    return {
        token for token in _normalize(value).split() if len(token) > 2 and token not in _STOPWORDS
    }
