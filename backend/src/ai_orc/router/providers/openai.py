import time

import openai

from ai_orc.router.providers.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    ModelInfo,
    ModelTier,
)

OPENAI_MODELS = [
    ModelInfo(
        name="gpt-4o",
        provider="openai",
        tier=ModelTier.HEAVY,
        context_window=128_000,
        cost_per_1k_input=0.005,
        cost_per_1k_output=0.015,
        supports_tools=True,
        supports_vision=True,
        max_output_tokens=4096,
    ),
    ModelInfo(
        name="gpt-4o-mini",
        provider="openai",
        tier=ModelTier.MEDIUM,
        context_window=128_000,
        cost_per_1k_input=0.00015,
        cost_per_1k_output=0.0006,
        supports_tools=True,
        supports_vision=True,
        max_output_tokens=16384,
    ),
    ModelInfo(
        name="gpt-3.5-turbo",
        provider="openai",
        tier=ModelTier.LIGHT,
        context_window=16_385,
        cost_per_1k_input=0.0005,
        cost_per_1k_output=0.0015,
        supports_tools=True,
        supports_vision=False,
        max_output_tokens=4096,
    ),
]


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, api_key: str):
        super().__init__(api_key=api_key)
        self.client = openai.AsyncOpenAI(api_key=api_key)

    @property
    def provider_name(self) -> str:
        return "openai"

    def available_models(self) -> list[ModelInfo]:
        return OPENAI_MODELS

    async def complete(self, request: LLMRequest) -> LLMResponse:
        model = request.model or "gpt-4o-mini"
        start = time.monotonic()

        messages: list[dict] = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        response = await self.client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
        )
        latency = (time.monotonic() - start) * 1000

        content = response.choices[0].message.content or ""
        usage = response.usage
        input_tokens = usage.prompt_tokens if usage else 0
        output_tokens = usage.completion_tokens if usage else 0

        model_info = self.get_model_info(model)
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
