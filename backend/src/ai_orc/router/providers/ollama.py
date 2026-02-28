import time

import httpx

from ai_orc.router.providers.base import (
    BaseLLMProvider,
    LLMRequest,
    LLMResponse,
    ModelInfo,
    ModelTier,
)

DEFAULT_OLLAMA_MODELS = [
    ModelInfo(
        name="llama3.2",
        provider="ollama",
        tier=ModelTier.LIGHT,
        context_window=128_000,
        cost_per_1k_input=0.0,
        cost_per_1k_output=0.0,
        supports_tools=True,
        supports_vision=False,
        max_output_tokens=4096,
    ),
    ModelInfo(
        name="mistral",
        provider="ollama",
        tier=ModelTier.LIGHT,
        context_window=32_000,
        cost_per_1k_input=0.0,
        cost_per_1k_output=0.0,
        supports_tools=True,
        supports_vision=False,
        max_output_tokens=4096,
    ),
    ModelInfo(
        name="codellama",
        provider="ollama",
        tier=ModelTier.MEDIUM,
        context_window=16_000,
        cost_per_1k_input=0.0,
        cost_per_1k_output=0.0,
        supports_tools=False,
        supports_vision=False,
        max_output_tokens=4096,
    ),
]


class OllamaProvider(BaseLLMProvider):
    def __init__(self, base_url: str = "http://localhost:11434"):
        super().__init__(base_url=base_url)
        self._http = httpx.AsyncClient(base_url=base_url, timeout=120.0)

    @property
    def provider_name(self) -> str:
        return "ollama"

    def available_models(self) -> list[ModelInfo]:
        return DEFAULT_OLLAMA_MODELS

    async def complete(self, request: LLMRequest) -> LLMResponse:
        model = request.model or "llama3.2"
        start = time.monotonic()

        payload: dict = {
            "model": model,
            "prompt": request.prompt,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt

        resp = await self._http.post("/api/generate", json=payload)
        resp.raise_for_status()
        data = resp.json()
        latency = (time.monotonic() - start) * 1000

        content = data.get("response", "")
        eval_count = data.get("eval_count", 0)
        prompt_eval_count = data.get("prompt_eval_count", 0)

        return LLMResponse(
            content=content,
            model=model,
            provider=self.provider_name,
            input_tokens=prompt_eval_count,
            output_tokens=eval_count,
            total_tokens=prompt_eval_count + eval_count,
            cost_usd=0.0,
            latency_ms=latency,
        )

    async def is_available(self) -> bool:
        try:
            resp = await self._http.get("/api/tags")
            return resp.status_code == 200
        except Exception:
            return False
