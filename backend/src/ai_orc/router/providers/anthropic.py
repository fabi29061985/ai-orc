import time

import anthropic

from ai_orc.router.providers.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    ModelInfo,
    ModelTier,
)

ANTHROPIC_MODELS = [
    ModelInfo(
        name="claude-sonnet-4-20250514",
        provider="anthropic",
        tier=ModelTier.HEAVY,
        context_window=200_000,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015,
        supports_tools=True,
        supports_vision=True,
        max_output_tokens=8192,
    ),
    ModelInfo(
        name="claude-3-5-sonnet-20241022",
        provider="anthropic",
        tier=ModelTier.MEDIUM,
        context_window=200_000,
        cost_per_1k_input=0.003,
        cost_per_1k_output=0.015,
        supports_tools=True,
        supports_vision=True,
        max_output_tokens=8192,
    ),
    ModelInfo(
        name="claude-3-5-haiku-20241022",
        provider="anthropic",
        tier=ModelTier.LIGHT,
        context_window=200_000,
        cost_per_1k_input=0.001,
        cost_per_1k_output=0.005,
        supports_tools=True,
        supports_vision=False,
        max_output_tokens=8192,
    ),
]


class AnthropicProvider(BaseLLMProvider):
    def __init__(self, api_key: str):
        super().__init__(api_key=api_key)
        self.client = anthropic.AsyncAnthropic(api_key=api_key)

    @property
    def provider_name(self) -> str:
        return "anthropic"

    def available_models(self) -> list[ModelInfo]:
        return ANTHROPIC_MODELS

    async def complete(self, request: LLMRequest) -> LLMResponse:
        model = request.model or "claude-sonnet-4-20250514"
        start = time.monotonic()

        kwargs: dict = {
            "model": model,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "messages": [{"role": "user", "content": request.prompt}],
        }
        if request.system_prompt:
            kwargs["system"] = request.system_prompt

        response = await self.client.messages.create(**kwargs)
        latency = (time.monotonic() - start) * 1000

        content = response.content[0].text if response.content else ""
        model_info = self.get_model_info(model)
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens

        cost = 0.0
        if model_info:
            cost = (
                (input_tokens / 1000) * model_info.cost_per_1k_input
                + (output_tokens / 1000) * model_info.cost_per_1k_output
            )

        return LLMResponse(
            content=content,
            model=model,
            provider=self.provider_name,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=cost,
            latency_ms=latency,
        )

    async def is_available(self) -> bool:
        return bool(self.api_key)
