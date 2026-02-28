from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum


class ModelTier(str, Enum):
    HEAVY = "heavy"
    MEDIUM = "medium"
    LIGHT = "light"


@dataclass
class LLMRequest:
    prompt: str
    system_prompt: str | None = None
    temperature: float = 0.7
    max_tokens: int = 4096
    model: str | None = None
    tier: ModelTier | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    metadata: dict = field(default_factory=dict)


@dataclass
class ModelInfo:
    name: str
    provider: str
    tier: ModelTier
    context_window: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    supports_tools: bool = True
    supports_vision: bool = False
    max_output_tokens: int = 4096


class BaseLLMProvider(ABC):
    """Base class for all LLM provider adapters."""

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key
        self.base_url = base_url

    @property
    @abstractmethod
    def provider_name(self) -> str: ...

    @abstractmethod
    def available_models(self) -> list[ModelInfo]: ...

    @abstractmethod
    async def complete(self, request: LLMRequest) -> LLMResponse: ...

    @abstractmethod
    async def is_available(self) -> bool: ...

    def get_model_info(self, model_name: str) -> ModelInfo | None:
        for model in self.available_models():
            if model.name == model_name:
                return model
        return None
