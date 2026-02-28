"""FastAPI application entrypoint for AI Orc."""

import json
import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from ai_orc.api.middleware import RateLimitMiddleware, RequestLoggingMiddleware
from ai_orc.api.routes import agents, departments, organizations, tasks, webhooks
from ai_orc.config import settings
from ai_orc.redis_client import close_redis, get_redis

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages active WebSocket connections for real-time updates."""

    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.active.remove(ws)

    async def broadcast(self, message: dict) -> None:
        data = json.dumps(message)
        for conn in self.active[:]:
            try:
                await conn.send_text(data)
            except Exception:
                self.active.remove(conn)


ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting AI Orc v%s", settings.app_name)
    await get_redis()
    yield
    await close_redis()
    logger.info("AI Orc shut down")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Hierarchical multi-agent AI process automation framework",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=200, window_seconds=60)

app.include_router(organizations.router, prefix=settings.api_prefix)
app.include_router(departments.router, prefix=settings.api_prefix)
app.include_router(tasks.router, prefix=settings.api_prefix)
app.include_router(agents.router, prefix=settings.api_prefix)
app.include_router(webhooks.router, prefix=settings.api_prefix)


@app.get("/health")
async def health_check() -> dict:
    return {"status": "healthy", "version": "0.1.0"}


@app.get(f"{settings.api_prefix}/costs")
async def get_cost_summary() -> dict:
    from ai_orc.router.cost_tracker import CostTracker

    redis_client = await get_redis()
    tracker = CostTracker(redis_client)
    return await tracker.get_summary()


@app.get(f"{settings.api_prefix}/router/health")
async def router_health() -> dict:
    from ai_orc.api.dependencies import get_llm_router

    router = await get_llm_router()
    return await router.health()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await ws.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
