"""Thin boundary around the OpenAI API.

Everything network-facing lives here behind the `StructuredLlm` protocol, so the
categorizer and all tests work with fakes — no test ever talks to the network.
A Protocol is Python's structural typing: any object with a matching method
satisfies it, like a TS interface, no inheritance needed.
"""

from dataclasses import dataclass
from typing import Protocol

from bank_insights.enrichment.schema import CategorizationResult


@dataclass(frozen=True)
class LlmUsage:
    """Token usage for one call — the raw material for cost tracking (issue #6)."""

    input_tokens: int
    output_tokens: int


class LlmError(Exception):
    """Any failure to obtain a schema-valid result from the model."""


class StructuredLlm(Protocol):
    def categorize_once(
        self, model: str, system_prompt: str, user_prompt: str
    ) -> tuple[CategorizationResult, LlmUsage]:
        """One API call. Raises LlmError on refusal, API error, or invalid output."""
        ...


class OpenAiLlm:
    """Real implementation. Constructed lazily so importing this module never
    requires an API key — only actually calling it does.
    """

    def __init__(self) -> None:
        from openai import OpenAI  # local import: keep the SDK optional at import time

        self._client = OpenAI()

    def categorize_once(
        self, model: str, system_prompt: str, user_prompt: str
    ) -> tuple[CategorizationResult, LlmUsage]:
        from openai import OpenAIError
        from pydantic import ValidationError

        try:
            response = self._client.responses.parse(
                model=model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                text_format=CategorizationResult,
            )
        except (OpenAIError, ValidationError) as exc:
            raise LlmError(str(exc)) from exc

        if response.output_parsed is None:
            raise LlmError("model returned no parsed output (refusal or empty response)")
        usage = LlmUsage(
            input_tokens=response.usage.input_tokens if response.usage else 0,
            output_tokens=response.usage.output_tokens if response.usage else 0,
        )
        return response.output_parsed, usage
