"""OpenCode Go OpenAI-compatible chat-completions adapter.

The adapter makes exactly one stateless call per analysis. It never retries,
never uses tools and never exposes the API key, prompt or raw response in logs.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass, replace
from typing import Literal
from urllib.parse import urlparse

import httpx2
from pydantic import SecretStr, ValidationError

from architecture_guardian.application.services.analysis_payload import (
    analysis_request_characters,
)
from architecture_guardian.domain.analysis import (
    AnalysisErrorCode,
    AnalysisHypothesis,
    AnalysisMetadata,
    AnalysisObservation,
    AnalysisStatus,
    ArchitectureAnalysisReport,
    ArchitectureAnalysisRequest,
    ArchitectureRecommendation,
    ArchitectureRisk,
    EvidenceReference,
    MissingInformation,
)
from architecture_guardian.domain.exceptions import DomainValidationError
from architecture_guardian.infrastructure.ai.http import (
    HttpResponse,
    HttpxJsonTransport,
    JsonHttpTransport,
)
from architecture_guardian.infrastructure.ai.prompts import SYSTEM_PROMPT, build_user_prompt
from architecture_guardian.infrastructure.ai.schemas import (
    AnalysisResponseSchema,
    EvidenceSchema,
    HypothesisSchema,
    ObservationSchema,
)

logger = logging.getLogger(__name__)

_PROVIDER_NAME = "opencode_go"
_TEMPERATURE = 0.1


@dataclass(frozen=True, slots=True)
class OpenCodeGoConfig:
    """Configuration for the OpenCode Go adapter."""

    api_key: SecretStr | None
    base_url: str
    model: str
    timeout_seconds: float
    max_output_tokens: int
    response_format: Literal["none", "json_object"]
    prompt_version: str
    user_agent: str
    max_response_bytes: int = 2_000_000

    def __post_init__(self) -> None:
        if self.base_url is None or not self.base_url.strip():
            raise ValueError("OpenCode Go base URL must not be empty")
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("OpenCode Go base URL must be an absolute HTTP(S) URL")
        for field_name in ("model", "prompt_version", "user_agent"):
            if not str(getattr(self, field_name)).strip():
                raise ValueError(f"OpenCode Go {field_name} must not be empty")
        if self.timeout_seconds <= 0:
            raise ValueError("OpenCode Go timeout must be positive")
        if self.max_output_tokens <= 0:
            raise ValueError("OpenCode Go max output tokens must be positive")
        if self.max_response_bytes <= 0:
            raise ValueError("OpenCode Go max response bytes must be positive")
        if self.response_format not in {"none", "json_object"}:
            raise ValueError("OpenCode Go response format must be 'none' or 'json_object'")


class OpenCodeGoArchitectureAnalysisProvider:
    """Call the OpenCode Go chat-completions endpoint once and validate its JSON."""

    def __init__(
        self,
        config: OpenCodeGoConfig,
        transport: JsonHttpTransport | None = None,
    ) -> None:
        self._config = config
        self._transport = transport if transport is not None else HttpxJsonTransport()

    async def analyze(self, request: ArchitectureAnalysisRequest) -> ArchitectureAnalysisReport:
        started = time.monotonic_ns()
        if self._config.api_key is None or not self._config.api_key.get_secret_value().strip():
            return self._error_report(
                AnalysisErrorCode.AI_NOT_CONFIGURED,
                "La cle API OpenCode Go n'est pas configuree.",
                self._metadata(0),
            )

        context_characters = analysis_request_characters(request)
        try:
            response = await self._transport.post(
                self._chat_completions_url(),
                headers=self._headers(),
                payload=self._payload(request),
                timeout_seconds=self._config.timeout_seconds,
            )
        except httpx2.TimeoutException:
            return self._with_context_characters(
                self._error_report(
                    AnalysisErrorCode.AI_TIMEOUT,
                    "Le fournisseur IA n'a pas repondu dans le delai configure.",
                    self._metadata(self._elapsed_ms(started)),
                ),
                context_characters,
            )
        except httpx2.RequestError:
            return self._with_context_characters(
                self._error_report(
                    AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE,
                    "Le fournisseur IA est injoignable.",
                    self._metadata(self._elapsed_ms(started)),
                ),
                context_characters,
            )
        except Exception as exc:
            logger.error("OpenCode Go transport raised %s", type(exc).__name__)
            return self._with_context_characters(
                self._error_report(
                    AnalysisErrorCode.AI_UNEXPECTED_ERROR,
                    "Le fournisseur IA a leve une erreur inattendue.",
                    self._metadata(self._elapsed_ms(started)),
                ),
                context_characters,
            )

        duration_ms = self._elapsed_ms(started)
        if response.status_code != 200:
            return self._with_context_characters(
                self._http_error(response.status_code, duration_ms),
                context_characters,
            )
        return self._with_context_characters(
            self._parse_success(response, duration_ms),
            context_characters,
        )

    @staticmethod
    def _with_context_characters(
        report: ArchitectureAnalysisReport,
        context_characters: int,
    ) -> ArchitectureAnalysisReport:
        return replace(
            report,
            metadata=replace(
                report.metadata,
                context_characters=context_characters,
            ),
        )

    def _payload(self, request: ArchitectureAnalysisRequest) -> dict[str, object]:
        payload: dict[str, object] = {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(request)},
            ],
            "max_tokens": self._config.max_output_tokens,
            "temperature": _TEMPERATURE,
        }
        if self._config.response_format == "json_object":
            payload["response_format"] = {"type": "json_object"}
        return payload

    def _headers(self) -> dict[str, str]:
        api_key = self._config.api_key
        if api_key is None:
            raise RuntimeError("API key must be checked before building headers")
        return {
            "Authorization": f"Bearer {api_key.get_secret_value()}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": self._config.user_agent,
            "x-opencode-session": uuid.uuid4().hex,
        }

    def _chat_completions_url(self) -> str:
        base = self._config.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def _http_error(self, status_code: int, duration_ms: int) -> ArchitectureAnalysisReport:
        logger.warning("OpenCode Go returned HTTP %s", status_code)
        if status_code in {401, 403}:
            code = AnalysisErrorCode.AI_AUTHENTICATION_FAILED
            message = "L'authentification aupres du fournisseur IA a echoue."
        elif status_code == 429:
            code = AnalysisErrorCode.AI_RATE_LIMITED
            message = "Le fournisseur IA a limite le debit de requetes."
        elif status_code in {408, 504}:
            code = AnalysisErrorCode.AI_TIMEOUT
            message = "Le fournisseur IA n'a pas repondu dans le delai configure."
        elif 500 <= status_code <= 599:
            code = AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE
            message = "Le fournisseur IA est temporairement indisponible."
        elif status_code in {404, 405}:
            code = AnalysisErrorCode.AI_PROVIDER_UNAVAILABLE
            message = "L'endpoint du fournisseur IA est introuvable."
        else:
            code = AnalysisErrorCode.AI_INVALID_RESPONSE
            message = f"Le fournisseur IA a rejete la requete (HTTP {status_code})."
        return self._error_report(code, message, self._metadata(duration_ms))

    def _parse_success(
        self,
        response: HttpResponse,
        duration_ms: int,
    ) -> ArchitectureAnalysisReport:
        if len(response.body) > self._config.max_response_bytes:
            return self._invalid_response(
                "La reponse du fournisseur IA depasse la taille autorisee.",
                self._metadata(duration_ms),
            )
        try:
            data = json.loads(response.body)
        except json.JSONDecodeError:
            return self._invalid_response(
                "La reponse du fournisseur IA n'est pas un JSON valide.",
                self._metadata(duration_ms),
            )
        if not isinstance(data, dict):
            return self._invalid_response(
                "La reponse du fournisseur IA n'est pas un objet JSON.",
                self._metadata(duration_ms),
            )

        usage = data.get("usage")
        if "error" in data:
            return self._invalid_response(
                "Le fournisseur IA a retourne une erreur dans sa reponse.",
                self._metadata(duration_ms, usage=usage),
            )

        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return self._invalid_response(
                "La reponse du fournisseur IA ne contient aucun choix.",
                self._metadata(duration_ms, usage=usage),
            )
        choice = choices[0]
        if not isinstance(choice, dict):
            return self._invalid_response(
                "La reponse du fournisseur IA est structurellement invalide.",
                self._metadata(duration_ms, usage=usage),
            )

        finish_reason_value = choice.get("finish_reason")
        finish_reason = (
            finish_reason_value
            if isinstance(finish_reason_value, str) and finish_reason_value.strip()
            else None
        )
        message = choice.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        reasoning_content = message.get("reasoning_content") if isinstance(message, dict) else None
        metadata = self._metadata(
            duration_ms,
            usage=usage,
            finish_reason=finish_reason,
            content_characters=len(content) if isinstance(content, str) else None,
            reasoning_characters=(
                len(reasoning_content) if isinstance(reasoning_content, str) else None
            ),
        )

        if finish_reason in {"content_filter", "refusal"}:
            return self._refused_report(metadata)
        if finish_reason == "length":
            return self._invalid_response(
                "La reponse du fournisseur IA a ete tronquee par la limite de tokens.",
                metadata,
            )
        if not isinstance(message, dict):
            return self._invalid_response(
                "La reponse du fournisseur IA ne contient aucun message.",
                metadata,
            )
        refusal = message.get("refusal")
        if isinstance(refusal, str) and refusal.strip():
            return self._refused_report(metadata)
        if not isinstance(content, str) or not content.strip():
            return self._invalid_response(
                "La reponse du fournisseur IA ne contient aucun contenu exploitable.",
                metadata,
            )

        try:
            parsed = AnalysisResponseSchema.model_validate_json(self._extract_json(content))
        except (ValidationError, ValueError) as exc:
            logger.warning("OpenCode Go response validation failed: %s", type(exc).__name__)
            return self._invalid_response(
                "La reponse du fournisseur IA ne respecte pas le schema attendu.",
                metadata,
            )

        try:
            return self._to_report(parsed, metadata)
        except DomainValidationError as exc:
            logger.warning("OpenCode Go response failed domain validation: %s", type(exc).__name__)
            return self._invalid_response(
                "La reponse du fournisseur IA contient des references ou des champs invalides.",
                metadata,
            )

    @staticmethod
    def _extract_json(content: str) -> str:
        text = content.strip()
        if not text.startswith("```"):
            return text
        first_newline = text.find("\n")
        text = text[3:] if first_newline == -1 else text[first_newline + 1 :]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3]
        return text.strip()

    def _to_report(
        self,
        parsed: AnalysisResponseSchema,
        metadata: AnalysisMetadata,
    ) -> ArchitectureAnalysisReport:
        return ArchitectureAnalysisReport(
            status=AnalysisStatus.COMPLETED,
            summary=parsed.summary,
            overall_assessment=parsed.overall_assessment,
            risks=tuple(
                ArchitectureRisk(
                    id=risk.id,
                    title=risk.title,
                    description=risk.description,
                    severity=risk.severity,
                    confidence=risk.confidence,
                    recommendation=risk.recommendation,
                    affected_element_ids=tuple(risk.affected_element_ids),
                    affected_relationship_ids=tuple(risk.affected_relationship_ids),
                    related_rule_ids=tuple(risk.related_rule_ids),
                    evidence=self._evidence(risk.evidence),
                )
                for risk in parsed.risks
            ),
            recommendations=tuple(
                ArchitectureRecommendation(
                    id=recommendation.id,
                    title=recommendation.title,
                    description=recommendation.description,
                    priority=recommendation.priority,
                    related_risk_ids=tuple(recommendation.related_risk_ids),
                    related_rule_ids=tuple(recommendation.related_rule_ids),
                    affected_element_ids=tuple(recommendation.affected_element_ids),
                    affected_relationship_ids=tuple(recommendation.affected_relationship_ids),
                    evidence=self._evidence(recommendation.evidence),
                )
                for recommendation in parsed.recommendations
            ),
            observations=tuple(
                self._observation(observation) for observation in parsed.observations
            ),
            hypotheses=tuple(self._hypothesis(hypothesis) for hypothesis in parsed.hypotheses),
            missing_information=tuple(
                MissingInformation(
                    id=item.id,
                    description=item.description,
                    impact=item.impact,
                    element_ids=tuple(item.element_ids),
                    relationship_ids=tuple(item.relationship_ids),
                    rule_ids=tuple(item.rule_ids),
                )
                for item in parsed.missing_information
            ),
            metadata=metadata,
        )

    @staticmethod
    def _evidence(
        evidence_items: list[EvidenceSchema],
    ) -> tuple[EvidenceReference, ...]:
        return tuple(
            EvidenceReference(
                source=item.source,
                description=item.description,
                element_id=item.element_id,
                relationship_id=item.relationship_id,
                rule_id=item.rule_id,
            )
            for item in evidence_items
        )

    @staticmethod
    def _observation(observation: ObservationSchema) -> AnalysisObservation:
        return AnalysisObservation(
            id=observation.id,
            text=observation.text,
            source=observation.source,
            element_ids=tuple(observation.element_ids),
            relationship_ids=tuple(observation.relationship_ids),
            rule_ids=tuple(observation.rule_ids),
        )

    @staticmethod
    def _hypothesis(hypothesis: HypothesisSchema) -> AnalysisHypothesis:
        return AnalysisHypothesis(
            id=hypothesis.id,
            text=hypothesis.text,
            rationale=hypothesis.rationale,
            element_ids=tuple(hypothesis.element_ids),
            relationship_ids=tuple(hypothesis.relationship_ids),
            rule_ids=tuple(hypothesis.rule_ids),
        )

    def _metadata(
        self,
        duration_ms: int,
        *,
        usage: object = None,
        finish_reason: str | None = None,
        content_characters: int | None = None,
        reasoning_characters: int | None = None,
    ) -> AnalysisMetadata:
        return AnalysisMetadata(
            provider=_PROVIDER_NAME,
            model=self._config.model,
            prompt_version=self._config.prompt_version,
            response_format=self._config.response_format,
            duration_ms=duration_ms,
            input_tokens=self._token(usage, "prompt_tokens"),
            output_tokens=self._token(usage, "completion_tokens"),
            total_tokens=self._token(usage, "total_tokens"),
            reasoning_tokens=self._reasoning_tokens(usage),
            finish_reason=finish_reason,
            content_characters=content_characters,
            reasoning_characters=reasoning_characters,
            max_output_tokens=self._config.max_output_tokens,
        )

    @staticmethod
    def _token(usage: object, key: str) -> int | None:
        if not isinstance(usage, dict):
            return None
        value = usage.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            return None
        return value

    @classmethod
    def _reasoning_tokens(cls, usage: object) -> int | None:
        if not isinstance(usage, dict):
            return None
        details = usage.get("completion_tokens_details")
        if isinstance(details, dict):
            value = details.get("reasoning_tokens")
            if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
                return value
        return cls._token(usage, "reasoning_tokens")

    def _invalid_response(
        self,
        message: str,
        metadata: AnalysisMetadata,
    ) -> ArchitectureAnalysisReport:
        return self._error_report(
            AnalysisErrorCode.AI_INVALID_RESPONSE,
            message,
            metadata,
        )

    def _refused_report(self, metadata: AnalysisMetadata) -> ArchitectureAnalysisReport:
        return self._error_report(
            AnalysisErrorCode.AI_REFUSED,
            "Le fournisseur IA a refuse d'analyser cette architecture.",
            metadata,
        )

    @staticmethod
    def _error_report(
        code: AnalysisErrorCode,
        message: str,
        metadata: AnalysisMetadata,
    ) -> ArchitectureAnalysisReport:
        status = (
            AnalysisStatus.REFUSED
            if code is AnalysisErrorCode.AI_REFUSED
            else AnalysisStatus.FAILED
        )
        return ArchitectureAnalysisReport(
            status=status,
            summary=message,
            metadata=metadata,
            error_code=code,
            error_message=message,
        )

    @staticmethod
    def _elapsed_ms(started_ns: int) -> int:
        return max(0, (time.monotonic_ns() - started_ns) // 1_000_000)
