"""Response schema for LLM categorization (ADR 0004).

This Pydantic model does double duty: OpenAI structured outputs derive the JSON
schema from it (the provider guarantees conformance), and we re-validate the
parsed result anyway — the schema language cannot express everything (e.g.
confidence bounds), and defense in depth is the rule.
"""

from pydantic import BaseModel, Field

from bank_insights.core.categories import Category


class CategorizationResult(BaseModel):
    """One transaction's categorization, as returned by the model."""

    category: Category
    # ge/le are validation bounds like z.number().min(0).max(1) in zod.
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(min_length=1, max_length=500)
