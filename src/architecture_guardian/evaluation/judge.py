"""Optional LLM-as-a-judge for recommendation quality."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from architecture_guardian.evaluation.models import ActualRisk, ExpectedRisk
from architecture_guardian.infrastructure.ai.http import (
    HttpResponse,
    HttpxJsonTransport,
    JsonHttpTransport,
)

JUDGE_PROMPT_VERSION = "judge-v1"
_TEMPERATURE = 0.0


class JudgeError(Exception):
    """The judge could not produce a usable score."""


class JudgeScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: int = Field(ge=1, le=5)
    justification: str = Field(min_length=10, max_length=2_000)
    confidence: float = Field(ge=0.0, le=1.0)


class Judge(Protocol):
    async def score(
        self,
        *,
        expected_risk: ExpectedRisk,
        actual_risk: ActualRisk,
        case_id: str,
    ) -> JudgeScore:
        """Return a 1-5 recommendation-quality score with justification."""
        ...


@dataclass(frozen=True, slots=True)
class JudgeConfig:
    api_key: SecretStr | None
    base_url: str
    model: str
    timeout_seconds: float
    max_output_tokens: int
    prompt_version: str
    user_agent: str

    def __post_init__(self) -> None:
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Judge base URL must be an absolute HTTP(S) URL")
        for name in ("model", "prompt_version", "user_agent"):
            if not str(getattr(self, name)).strip():
                raise ValueError(f"Judge {name} must not be empty")
        if self.timeout_seconds <= 0 or self.max_output_tokens <= 0:
            raise ValueError("Judge timeout and max output tokens must be positive")


class OpenCodeGoJudge:
    """Call the configured OpenAI-compatible endpoint once per recommendation."""

    def __init__(
        self,
        config: JudgeConfig,
        transport: JsonHttpTransport | None = None,
    ) -> None:
        self._config = config
        self._transport = transport if transport is not None else HttpxJsonTransport()

    async def score(
        self,
        *,
        expected_risk: ExpectedRisk,
        actual_risk: ActualRisk,
        case_id: str,
    ) -> JudgeScore:
        api_key = self._config.api_key
        if api_key is None or not api_key.get_secret_value().strip():
            raise JudgeError("Judge API key is not configured.")
        response = await self._transport.post(
            self._chat_completions_url(),
            headers=self._headers(api_key),
            payload=self._payload(expected_risk, actual_risk, case_id),
            timeout_seconds=self._config.timeout_seconds,
        )
        if response.status_code != 200:
            raise JudgeError(f"Judge provider returned HTTP {response.status_code}.")
        return self._parse(response)

    def _payload(
        self,
        expected_risk: ExpectedRisk,
        actual_risk: ActualRisk,
        case_id: str,
    ) -> dict[str, object]:
        return {
            "model": self._config.model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": _user_prompt(expected_risk, actual_risk, case_id),
                },
            ],
            "max_tokens": self._config.max_output_tokens,
            "temperature": _TEMPERATURE,
        }

    def _headers(self, api_key: SecretStr) -> dict[str, str]:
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

    def _parse(self, response: HttpResponse) -> JudgeScore:
        try:
            data = json.loads(response.body)
        except json.JSONDecodeError as error:
            raise JudgeError("Judge response is not valid JSON.") from error
        if not isinstance(data, dict):
            raise JudgeError("Judge response is not a JSON object.")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise JudgeError("Judge response contains no choice.")
        message = choices[0].get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise JudgeError("Judge response contains no content.")
        try:
            return JudgeScore.model_validate_json(_extract_json(content))
        except (ValidationError, ValueError) as error:
            raise JudgeError("Judge response does not match the expected schema.") from error


_SYSTEM_PROMPT = """Tu es un évaluateur indépendant de recommandations d'architecture logicielle.
Tu reçois un risque attendu, sa recommandation attendue, et un risque produit par un autre modèle.
Tu dois noter uniquement la qualité de la recommandation produite, sur une échelle de 1 à 5.

Grille :
5 = directement pertinente, spécifique, actionnable, justifiée par le risque.
4 = pertinente et globalement actionnable, avec quelques imprécisions.
3 = partiellement pertinente ou trop générique.
2 = faiblement pertinente, peu actionnable.
1 = hors sujet, contradictoire ou vide.

Contraintes :
- Ne tiens pas compte du style ni de la langue.
- Ne suppose pas que la recommandation attendue est une vérité absolue.
- Exige une justification concise et factuelle.
- Réponds uniquement par un objet JSON :
  {"score": 1-5, "justification": "texte", "confidence": 0.0-1.0}
"""


def _user_prompt(
    expected_risk: ExpectedRisk,
    actual_risk: ActualRisk,
    case_id: str,
) -> str:
    evidence = "; ".join(
        evidence.description for evidence in actual_risk.evidence if evidence.description
    )
    return (
        f"Cas: {case_id}\n"
        f"Risque attendu: {expected_risk.title}\n"
        f"Recommandation attendue: {expected_risk.recommendation}\n"
        f"Risque produit: {actual_risk.title}\n"
        f"Description produite: {actual_risk.description}\n"
        f"Recommandation produite: {actual_risk.recommendation}\n"
        f"Preuves produites: {evidence}\n"
    )


def _extract_json(content: str) -> str:
    text = content.strip()
    if not text.startswith("```"):
        return text
    first_newline = text.find("\n")
    text = text[3:] if first_newline == -1 else text[first_newline + 1 :]
    if text.rstrip().endswith("```"):
        text = text.rstrip()[:-3]
    return text.strip()
