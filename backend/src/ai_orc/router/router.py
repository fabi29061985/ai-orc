"""Central LLM Router - analyzes requests and routes to the optimal model."""

import logging
import uuid

import redis.asyncio as redis_lib

from ai_orc.config import settings
from ai_orc.router.cost_tracker import CostTracker, UsageRecord
from ai_orc.router.fallback import FallbackExecutor
from ai_orc.router.providers.anthropic import AnthropicProvider
from ai_orc.router.providers.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    ModelTier,
)
from ai_orc.router.providers.ollama import OllamaProvider
from ai_orc.router.providers.openai import OpenAIProvider
from ai_orc.router.scoring import score_request

logger = logging.getLogger(__name__)


class LLMRouter:
    """Intelligent router that selects the optimal LLM based on request analysis."""

    def __init__(
        self,
        redis_client: redis_lib.Redis | None = None,
        providers: dict[str, BaseLLMProvider] | None = None,
    ):
        self._providers: dict[str, BaseLLMProvider] = providers or self._init_providers()
        self._fallback = FallbackExecutor(self._providers)
        self._cost_tracker = CostTracker(redis_client) if redis_client else None

    @staticmethod
    def _init_providers() -> dict[str, BaseLLMProvider]:
        providers: dict[str, BaseLLMProvider] = {}
        if settings.llm.anthropic_api_key:
            providers["anthropic"] = AnthropicProvider(settings.llm.anthropic_api_key)
        if settings.llm.openai_api_key:
            providers["openai"] = OpenAIProvider(settings.llm.openai_api_key)
        providers["ollama"] = OllamaProvider(settings.llm.ollama_base_url)
        return providers

    def _resolve_model_and_provider(
        self, tier: ModelTier
    ) -> tuple[str, str]:
        """Map a tier to the configured default model and its provider."""
        tier_to_config = {
            ModelTier.HEAVY: settings.llm.default_heavy_model,
            ModelTier.MEDIUM: settings.llm.default_medium_model,
            ModelTier.LIGHT: settings.llm.default_light_model,
        }
        model = tier_to_config[tier]

        for provider in self._providers.values():
            info = provider.get_model_info(model)
            if info:
                return model, info.provider

        available = list(self._providers.keys())
        return model, available[0] if available else "ollama"

    async def route(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        force_tier: ModelTier | None = None,
        force_model: str | None = None,
        task_id: str | None = None,
        dept_id: str | None = None,
        org_id: str | None = None,
    ) -> LLMResponse:
        """Analyze, route, and execute a request against the best LLM."""
        request_id = str(uuid.uuid4())

        if force_model:
            request = LLMRequest(
                prompt=prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
                model=force_model,
            )
            for provider in self._providers.values():
                if provider.get_model_info(force_model):
                    response = await provider.complete(request)
                    await self._track(request_id, response, task_id, dept_id, org_id)
                    return response

        score = score_request(prompt, system_prompt)
        tier = force_tier or score.recommended_tier

        logger.info(
            "Request %s scored %.2f -> tier %s",
            request_id,
            score.total,
            tier.value,
        )

        request = LLMRequest(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            tier=tier,
        )

        response = await self._fallback.execute_with_fallback(request, tier)
        await self._track(request_id, response, task_id, dept_id, org_id)
        return response

    async def _track(
        self,
        request_id: str,
        response: LLMResponse,
        task_id: str | None,
        dept_id: str | None,
        org_id: str | None,
    ) -> None:
        if self._cost_tracker is None:
            return
        await self._cost_tracker.record(
            UsageRecord(
                request_id=request_id,
                model=response.model,
                provider=response.provider,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                cost_usd=response.cost_usd,
                latency_ms=response.latency_ms,
                task_id=task_id,
                dept_id=dept_id,
                org_id=org_id,
            )
        )

    async def health(self) -> dict[str, bool]:
        result = {}
        for name, provider in self._providers.items():
            result[name] = await provider.is_available()
        return result
