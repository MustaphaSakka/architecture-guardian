"""Composition root for optional AI analysis."""

from __future__ import annotations

from architecture_guardian.application.ports import ArchitectureAnalysisProvider, Observability
from architecture_guardian.application.services import (
    AnalysisContextBuilder,
    AnalysisContextLimits,
    AnalysisGroundingValidator,
)
from architecture_guardian.application.use_cases import AnalyzeArchitecture
from architecture_guardian.infrastructure.ai import (
    DisabledArchitectureAnalysisProvider,
    MockArchitectureAnalysisProvider,
    OpenCodeGoArchitectureAnalysisProvider,
    OpenCodeGoConfig,
)
from architecture_guardian.infrastructure.config import Settings


def create_analysis_provider(settings: Settings) -> ArchitectureAnalysisProvider:
    """Select the configured provider without performing any network call."""
    if not settings.ai_enabled or settings.ai_provider == "disabled":
        return DisabledArchitectureAnalysisProvider()
    if settings.ai_provider == "mock":
        return MockArchitectureAnalysisProvider()
    return OpenCodeGoArchitectureAnalysisProvider(
        OpenCodeGoConfig(
            api_key=settings.opencode_api_key,
            base_url=settings.ai_base_url,
            model=settings.ai_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_output_tokens=settings.ai_max_output_tokens,
            response_format=settings.ai_response_format,
            prompt_version=settings.ai_prompt_version,
            user_agent=f"{settings.app_name}/{settings.app_version}",
            environment=settings.environment,
            capture_raw_response=settings.ai_capture_raw_response,
            raw_response_dir=settings.ai_raw_response_dir,
            raw_response_max_bytes=settings.ai_raw_response_max_bytes,
        )
    )


def create_analyze_architecture(
    settings: Settings,
    observability: Observability | None = None,
) -> AnalyzeArchitecture:
    """Build the qualitative analysis use case with its configured collaborators."""
    return AnalyzeArchitecture(
        provider=create_analysis_provider(settings),
        context_builder=AnalysisContextBuilder(
            AnalysisContextLimits(
                max_input_chars=settings.ai_max_input_chars,
                include_descriptions=settings.ai_include_descriptions,
                include_properties=settings.ai_include_properties,
                max_description_chars=settings.ai_max_description_chars,
                max_property_value_chars=settings.ai_max_property_value_chars,
                max_properties_per_element=settings.ai_max_properties_per_element,
            )
        ),
        grounding_validator=AnalysisGroundingValidator(),
        enabled=settings.ai_enabled and settings.ai_provider != "disabled",
        observability=observability,
    )
