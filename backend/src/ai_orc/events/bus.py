"""RabbitMQ event bus with async support via aio-pika."""

import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import aio_pika
from aio_pika import ExchangeType, Message
from aio_pika.abc import AbstractIncomingMessage

from ai_orc.config import settings
from ai_orc.events.events import EVENT_EXCHANGE_MAP, Event, EventType, Exchange

logger = logging.getLogger(__name__)

EventHandler = Callable[[Event], Awaitable[None]]

DLX_EXCHANGE = "ai_orc.dlx"
DLX_QUEUE = "ai_orc.dead_letters"


class EventBus:
    """Async RabbitMQ-backed event bus for inter-layer communication."""

    def __init__(self, url: str | None = None):
        self._url = url or settings.rabbitmq.url
        self._connection: aio_pika.abc.AbstractRobustConnection | None = None
        self._channel: aio_pika.abc.AbstractChannel | None = None
        self._exchanges: dict[str, aio_pika.abc.AbstractExchange] = {}
        self._handlers: dict[EventType, list[EventHandler]] = {}

    async def connect(self) -> None:
        self._connection = await aio_pika.connect_robust(self._url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=10)

        dlx = await self._channel.declare_exchange(DLX_EXCHANGE, ExchangeType.FANOUT, durable=True)
        dlq = await self._channel.declare_queue(DLX_QUEUE, durable=True)
        await dlq.bind(dlx)

        for exchange_name in Exchange:
            exchange = await self._channel.declare_exchange(
                exchange_name.value, ExchangeType.TOPIC, durable=True
            )
            self._exchanges[exchange_name.value] = exchange

        logger.info("EventBus connected to RabbitMQ")

    async def disconnect(self) -> None:
        if self._connection:
            await self._connection.close()
            self._connection = None
            self._channel = None
            self._exchanges.clear()
            logger.info("EventBus disconnected")

    async def publish(self, event: Event) -> None:
        if not self._channel:
            raise RuntimeError("EventBus not connected")

        exchange_enum = EVENT_EXCHANGE_MAP.get(event.event_type)
        if exchange_enum is None:
            logger.warning("No exchange mapping for event type: %s", event.event_type)
            return

        exchange = self._exchanges.get(exchange_enum.value)
        if exchange is None:
            logger.error("Exchange not declared: %s", exchange_enum.value)
            return

        body = json.dumps(event.to_dict()).encode()
        message = Message(
            body=body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            headers={"event_type": event.event_type.value},
        )

        routing_key = event.event_type.value
        await exchange.publish(message, routing_key=routing_key)
        logger.debug("Published event %s to %s", event.event_type.value, exchange_enum.value)

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    async def start_consuming(self, queue_name: str, event_types: list[EventType]) -> None:
        """Declare a queue, bind it to relevant exchanges, and start consuming."""
        if not self._channel:
            raise RuntimeError("EventBus not connected")

        queue = await self._channel.declare_queue(
            queue_name,
            durable=True,
            arguments={
                "x-dead-letter-exchange": DLX_EXCHANGE,
            },
        )

        for et in event_types:
            exchange_enum = EVENT_EXCHANGE_MAP.get(et)
            if exchange_enum is None:
                continue
            exchange = self._exchanges.get(exchange_enum.value)
            if exchange:
                await queue.bind(exchange, routing_key=et.value)

        async def on_message(message: AbstractIncomingMessage) -> None:
            async with message.process():
                try:
                    data = json.loads(message.body)
                    event = Event.from_dict(data)
                    handlers = self._handlers.get(event.event_type, [])
                    for handler in handlers:
                        await handler(event)
                except Exception:
                    logger.exception("Error processing message from queue %s", queue_name)
                    raise

        await queue.consume(on_message)
        logger.info("Consuming from queue '%s' for events: %s", queue_name, event_types)
