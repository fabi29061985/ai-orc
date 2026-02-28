"""Fallback strategy for handling LLM provider failures."""

import logging
from dataclasses import dataclass, field

from ai_orc.router.providers.base import BaseLLMProvider, LLMRequest, LLMResponse, ModelTier

logger = logging.getLogger(__name__)


@dataclass
class FallbackChain:
    """Ordered list of provider+model pairs to try on failure."""

    entries: list[tuple[str, str]] = field(default_factory=list)


DEFAULT_FALLBACK_CHAINS: dict[ModelTier, list[tuple[str, str]]] = {
    ModelTier.HEAVY: [
        ("anthropic", "claude-sonnet-4-20250514"),
        ("openai", "gpt-4o"),
        ("anthropic", "claude-3-5-sonnet-20241022"),
        ("ollama", "llama3.2"),
    ],
    ModelTier.MEDIUM: [
        ("openai", "gpt-4o-mini"),
        ("anthropic", "claude-3-5-sonnet-20241022"),
        ("ollama", "llama3.2"),
    ],
    ModelTier.LIGHT: [
        ("ollama", "llama3.2"),
        ("anthropic", "claude-3-5-haiku-20241022"),
        ("openai", "gpt-3.5-turbo"),
    ],
}


class FallbackExecutor:
    def __init__(self, providers: dict[str, BaseLLMProvider]):
        self._providers = providers

    async def execute_with_fallback(
        self,
        request: LLMRequest,
        tier: ModelTier,
        chains: dict[ModelTier, list[tuple[str, str]]] | None = None,
    ) -> LLMResponse:
        fallback_chains = chains or DEFAULT_FALLBACK_CHAINS
        chain = fallback_chains.get(tier, [])

        last_error: Exception | None = None
        for provider_name, model_name in chain:
            provider = self._providers.get(provider_name)
            if provider is None:
                continue

            if not await provider.is_available():
                logger.warning("Provider %s not available, skipping", provider_name)
                continue

            try:
                req = LLMRequest(
                    prompt=request.prompt,
                    system_prompt=request.system_prompt,
                    temperature=request.temperature,
                    max_tokens=request.max_tokens,
                    model=model_name,
                    metadata=request.metadata,
                )
                return await provider.complete(req)
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "Provider %s model %s failed: %s. Trying next.",
                    provider_name,
                    model_name,
                    exc,
                )

        raise RuntimeError(
            f"All providers in fallback chain for tier {tier} failed. "
            f"Last error: {last_error}"
        )
