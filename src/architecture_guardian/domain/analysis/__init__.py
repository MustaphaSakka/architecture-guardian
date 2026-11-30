"""Framework-independent qualitative architecture analysis model."""

from architecture_guardian.domain.analysis.context import (
    AnalysisElementContext,
    AnalysisFindingContext,
    AnalysisRelationshipContext,
    AnalysisRuleContext,
    ArchitectureAnalysisRequest,
)
from architecture_guardian.domain.analysis.enums import (
    AnalysisErrorCode,
    AnalysisSource,
    AnalysisStatus,
    OverallAssessment,
    RiskSeverity,
)
from architecture_guardian.domain.analysis.report import (
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    ArchitectureAnalysisReport,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    GroundingWarning,
    MissingInformation,
)

__all__ = [
    "AnalysisElementContext",
    "AnalysisErrorCode",
    "AnalysisFindingContext",
    "AnalysisHypothesis",
    "AnalysisMetadata",
    "AnalysisObservation",
    "AnalysisRelationshipContext",
    "AnalysisRuleContext",
    "AnalysisSource",
    "AnalysisStatus",
    "ArchitectureAnalysisReport",
    "ArchitectureAnalysisRequest",
    "ArchitectureRecommendation",
    "ArchitectureRisk",
    "EvidenceReference",
    "GroundingWarning",
    "MissingInformation",
    "OverallAssessment",
    "RiskSeverity",
]
