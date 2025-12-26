"""
Model pricing database with current rates for major LLM providers.

Prices are in USD per 1M tokens (input/output).
Last updated: December 2024
"""

from dataclasses import dataclass
from typing import Dict, Optional
from enum import Enum


class Provider(Enum):
    """Supported LLM providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    MISTRAL = "mistral"
    COHERE = "cohere"
    META = "meta"


@dataclass
class ModelPricing:
    """Pricing information for a model."""
    model_id: str
    provider: Provider
    input_price_per_million: float  # USD per 1M input tokens
    output_price_per_million: float  # USD per 1M output tokens
    display_name: Optional[str] = None
    context_window: Optional[int] = None

    @property
    def input_price_per_token(self) -> float:
        """Price per single input token."""
        return self.input_price_per_million / 1_000_000

    @property
    def output_price_per_token(self) -> float:
        """Price per single output token."""
        return self.output_price_per_million / 1_000_000

    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate total cost for given token counts."""
        input_cost = input_tokens * self.input_price_per_token
        output_cost = output_tokens * self.output_price_per_token
        return input_cost + output_cost


# Pricing database - prices in USD per 1M tokens
# Updated December 2024
PRICING_DATABASE: Dict[str, ModelPricing] = {
    # OpenAI Models
    "gpt-4o": ModelPricing(
        model_id="gpt-4o",
        provider=Provider.OPENAI,
        input_price_per_million=2.50,
        output_price_per_million=10.00,
        display_name="GPT-4o",
        context_window=128000,
    ),
    "gpt-4o-mini": ModelPricing(
        model_id="gpt-4o-mini",
        provider=Provider.OPENAI,
        input_price_per_million=0.15,
        output_price_per_million=0.60,
        display_name="GPT-4o Mini",
        context_window=128000,
    ),
    "gpt-4-turbo": ModelPricing(
        model_id="gpt-4-turbo",
        provider=Provider.OPENAI,
        input_price_per_million=10.00,
        output_price_per_million=30.00,
        display_name="GPT-4 Turbo",
        context_window=128000,
    ),
    "gpt-4": ModelPricing(
        model_id="gpt-4",
        provider=Provider.OPENAI,
        input_price_per_million=30.00,
        output_price_per_million=60.00,
        display_name="GPT-4",
        context_window=8192,
    ),
    "gpt-3.5-turbo": ModelPricing(
        model_id="gpt-3.5-turbo",
        provider=Provider.OPENAI,
        input_price_per_million=0.50,
        output_price_per_million=1.50,
        display_name="GPT-3.5 Turbo",
        context_window=16385,
    ),
    "o1": ModelPricing(
        model_id="o1",
        provider=Provider.OPENAI,
        input_price_per_million=15.00,
        output_price_per_million=60.00,
        display_name="o1",
        context_window=200000,
    ),
    "o1-mini": ModelPricing(
        model_id="o1-mini",
        provider=Provider.OPENAI,
        input_price_per_million=3.00,
        output_price_per_million=12.00,
        display_name="o1-mini",
        context_window=128000,
    ),
    "o1-pro": ModelPricing(
        model_id="o1-pro",
        provider=Provider.OPENAI,
        input_price_per_million=150.00,
        output_price_per_million=600.00,
        display_name="o1-pro",
        context_window=200000,
    ),

    # Anthropic Models
    "claude-3-5-sonnet-20241022": ModelPricing(
        model_id="claude-3-5-sonnet-20241022",
        provider=Provider.ANTHROPIC,
        input_price_per_million=3.00,
        output_price_per_million=15.00,
        display_name="Claude 3.5 Sonnet",
        context_window=200000,
    ),
    "claude-3-5-sonnet": ModelPricing(
        model_id="claude-3-5-sonnet",
        provider=Provider.ANTHROPIC,
        input_price_per_million=3.00,
        output_price_per_million=15.00,
        display_name="Claude 3.5 Sonnet",
        context_window=200000,
    ),
    "claude-3-5-haiku": ModelPricing(
        model_id="claude-3-5-haiku",
        provider=Provider.ANTHROPIC,
        input_price_per_million=0.80,
        output_price_per_million=4.00,
        display_name="Claude 3.5 Haiku",
        context_window=200000,
    ),
    "claude-3-opus": ModelPricing(
        model_id="claude-3-opus",
        provider=Provider.ANTHROPIC,
        input_price_per_million=15.00,
        output_price_per_million=75.00,
        display_name="Claude 3 Opus",
        context_window=200000,
    ),
    "claude-3-sonnet": ModelPricing(
        model_id="claude-3-sonnet",
        provider=Provider.ANTHROPIC,
        input_price_per_million=3.00,
        output_price_per_million=15.00,
        display_name="Claude 3 Sonnet",
        context_window=200000,
    ),
    "claude-3-haiku": ModelPricing(
        model_id="claude-3-haiku",
        provider=Provider.ANTHROPIC,
        input_price_per_million=0.25,
        output_price_per_million=1.25,
        display_name="Claude 3 Haiku",
        context_window=200000,
    ),
    "claude-opus-4": ModelPricing(
        model_id="claude-opus-4",
        provider=Provider.ANTHROPIC,
        input_price_per_million=15.00,
        output_price_per_million=75.00,
        display_name="Claude Opus 4",
        context_window=200000,
    ),
    "claude-sonnet-4": ModelPricing(
        model_id="claude-sonnet-4",
        provider=Provider.ANTHROPIC,
        input_price_per_million=3.00,
        output_price_per_million=15.00,
        display_name="Claude Sonnet 4",
        context_window=200000,
    ),

    # Google Models
    "gemini-2.0-flash": ModelPricing(
        model_id="gemini-2.0-flash",
        provider=Provider.GOOGLE,
        input_price_per_million=0.10,
        output_price_per_million=0.40,
        display_name="Gemini 2.0 Flash",
        context_window=1000000,
    ),
    "gemini-1.5-pro": ModelPricing(
        model_id="gemini-1.5-pro",
        provider=Provider.GOOGLE,
        input_price_per_million=1.25,
        output_price_per_million=5.00,
        display_name="Gemini 1.5 Pro",
        context_window=2000000,
    ),
    "gemini-1.5-flash": ModelPricing(
        model_id="gemini-1.5-flash",
        provider=Provider.GOOGLE,
        input_price_per_million=0.075,
        output_price_per_million=0.30,
        display_name="Gemini 1.5 Flash",
        context_window=1000000,
    ),
    "gemini-1.0-pro": ModelPricing(
        model_id="gemini-1.0-pro",
        provider=Provider.GOOGLE,
        input_price_per_million=0.50,
        output_price_per_million=1.50,
        display_name="Gemini 1.0 Pro",
        context_window=32000,
    ),

    # Mistral Models
    "mistral-large": ModelPricing(
        model_id="mistral-large",
        provider=Provider.MISTRAL,
        input_price_per_million=2.00,
        output_price_per_million=6.00,
        display_name="Mistral Large",
        context_window=128000,
    ),
    "mistral-medium": ModelPricing(
        model_id="mistral-medium",
        provider=Provider.MISTRAL,
        input_price_per_million=2.70,
        output_price_per_million=8.10,
        display_name="Mistral Medium",
        context_window=32000,
    ),
    "mistral-small": ModelPricing(
        model_id="mistral-small",
        provider=Provider.MISTRAL,
        input_price_per_million=0.20,
        output_price_per_million=0.60,
        display_name="Mistral Small",
        context_window=32000,
    ),
    "codestral": ModelPricing(
        model_id="codestral",
        provider=Provider.MISTRAL,
        input_price_per_million=0.20,
        output_price_per_million=0.60,
        display_name="Codestral",
        context_window=32000,
    ),
    "mixtral-8x7b": ModelPricing(
        model_id="mixtral-8x7b",
        provider=Provider.MISTRAL,
        input_price_per_million=0.70,
        output_price_per_million=0.70,
        display_name="Mixtral 8x7B",
        context_window=32000,
    ),

    # Cohere Models
    "command-r-plus": ModelPricing(
        model_id="command-r-plus",
        provider=Provider.COHERE,
        input_price_per_million=2.50,
        output_price_per_million=10.00,
        display_name="Command R+",
        context_window=128000,
    ),
    "command-r": ModelPricing(
        model_id="command-r",
        provider=Provider.COHERE,
        input_price_per_million=0.15,
        output_price_per_million=0.60,
        display_name="Command R",
        context_window=128000,
    ),

    # Meta Models (via various providers)
    "llama-3.1-405b": ModelPricing(
        model_id="llama-3.1-405b",
        provider=Provider.META,
        input_price_per_million=3.00,
        output_price_per_million=3.00,
        display_name="Llama 3.1 405B",
        context_window=128000,
    ),
    "llama-3.1-70b": ModelPricing(
        model_id="llama-3.1-70b",
        provider=Provider.META,
        input_price_per_million=0.35,
        output_price_per_million=0.40,
        display_name="Llama 3.1 70B",
        context_window=128000,
    ),
    "llama-3.1-8b": ModelPricing(
        model_id="llama-3.1-8b",
        provider=Provider.META,
        input_price_per_million=0.05,
        output_price_per_million=0.08,
        display_name="Llama 3.1 8B",
        context_window=128000,
    ),
}


def get_pricing(model_id: str) -> Optional[ModelPricing]:
    """
    Get pricing for a model by ID.

    Supports exact matches and common aliases.
    """
    # Try exact match first
    if model_id in PRICING_DATABASE:
        return PRICING_DATABASE[model_id]

    # Try case-insensitive match
    model_lower = model_id.lower()
    for key, pricing in PRICING_DATABASE.items():
        if key.lower() == model_lower:
            return pricing

    # Try partial match for versioned models
    for key, pricing in PRICING_DATABASE.items():
        if model_lower.startswith(key.lower()) or key.lower().startswith(model_lower):
            return pricing

    return None


def list_models(provider: Optional[Provider] = None) -> Dict[str, ModelPricing]:
    """List all models, optionally filtered by provider."""
    if provider is None:
        return PRICING_DATABASE.copy()

    return {
        model_id: pricing
        for model_id, pricing in PRICING_DATABASE.items()
        if pricing.provider == provider
    }


def add_custom_model(
    model_id: str,
    provider: Provider,
    input_price_per_million: float,
    output_price_per_million: float,
    display_name: Optional[str] = None,
    context_window: Optional[int] = None,
) -> ModelPricing:
    """Add a custom model to the pricing database."""
    pricing = ModelPricing(
        model_id=model_id,
        provider=provider,
        input_price_per_million=input_price_per_million,
        output_price_per_million=output_price_per_million,
        display_name=display_name,
        context_window=context_window,
    )
    PRICING_DATABASE[model_id] = pricing
    return pricing
