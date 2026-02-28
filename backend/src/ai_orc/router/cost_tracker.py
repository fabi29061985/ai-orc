"""Tracks LLM usage costs per task, department, and organization."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import redis.asyncio as redis


@dataclass
class UsageRecord:
    request_id: str
    model: str
    provider: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    task_id: str | None = None
    dept_id: str | None = None
    org_id: str | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class CostTracker:
    """Persists usage data in Redis for real-time cost dashboards."""

    KEY_PREFIX = "ai_orc:costs"

    def __init__(self, redis_client: redis.Redis):
        self._redis = redis_client

    async def record(self, usage: UsageRecord) -> None:
        pipe = self._redis.pipeline()

        record_data = {
            "model": usage.model,
            "provider": usage.provider,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cost_usd": str(usage.cost_usd),
            "latency_ms": str(usage.latency_ms),
            "timestamp": usage.timestamp.isoformat(),
        }
        pipe.hset(f"{self.KEY_PREFIX}:records:{usage.request_id}", mapping=record_data)
        pipe.expire(f"{self.KEY_PREFIX}:records:{usage.request_id}", 86400 * 30)

        pipe.incrbyfloat(f"{self.KEY_PREFIX}:total_cost", usage.cost_usd)
        pipe.incrby(f"{self.KEY_PREFIX}:total_tokens", usage.input_tokens + usage.output_tokens)
        pipe.incrby(f"{self.KEY_PREFIX}:request_count", 1)

        if usage.org_id:
            pipe.incrbyfloat(f"{self.KEY_PREFIX}:org:{usage.org_id}:cost", usage.cost_usd)
            pipe.incrby(
                f"{self.KEY_PREFIX}:org:{usage.org_id}:tokens",
                usage.input_tokens + usage.output_tokens,
            )

        if usage.dept_id:
            pipe.incrbyfloat(f"{self.KEY_PREFIX}:dept:{usage.dept_id}:cost", usage.cost_usd)

        if usage.task_id:
            pipe.incrbyfloat(f"{self.KEY_PREFIX}:task:{usage.task_id}:cost", usage.cost_usd)

        await pipe.execute()

    async def get_total_cost(self) -> float:
        val = await self._redis.get(f"{self.KEY_PREFIX}:total_cost")
        return float(val) if val else 0.0

    async def get_org_cost(self, org_id: str) -> float:
        val = await self._redis.get(f"{self.KEY_PREFIX}:org:{org_id}:cost")
        return float(val) if val else 0.0

    async def get_dept_cost(self, dept_id: str) -> float:
        val = await self._redis.get(f"{self.KEY_PREFIX}:dept:{dept_id}:cost")
        return float(val) if val else 0.0

    async def get_task_cost(self, task_id: str) -> float:
        val = await self._redis.get(f"{self.KEY_PREFIX}:task:{task_id}:cost")
        return float(val) if val else 0.0

    async def get_summary(self) -> dict:
        pipe = self._redis.pipeline()
        pipe.get(f"{self.KEY_PREFIX}:total_cost")
        pipe.get(f"{self.KEY_PREFIX}:total_tokens")
        pipe.get(f"{self.KEY_PREFIX}:request_count")
        results = await pipe.execute()

        return {
            "total_cost_usd": float(results[0]) if results[0] else 0.0,
            "total_tokens": int(results[1]) if results[1] else 0,
            "request_count": int(results[2]) if results[2] else 0,
        }
