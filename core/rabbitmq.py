import aio_pika
import json
from typing import Any
from core.config import settings


async def get_rabbitmq_connection() -> aio_pika.RobustConnection:
    """Creates a robust connection to RabbitMQ."""
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URI)
    return connection


class RabbitMQPublisher:
    """Helper class to publish messages to a RabbitMQ queue."""

    def __init__(self, queue_name: str = settings.RABBITMQ_QUEUE):
        self.queue_name = queue_name
        self._connection = None
        self._channel = None

    async def connect(self):
        self._connection = await get_rabbitmq_connection()
        self._channel = await self._connection.channel()
        # Declare the queue consistently to ensure it exists
        await self._channel.declare_queue(self.queue_name, durable=True)

    async def publish_job(self, job_id: str, payload: dict[str, Any]):
        """Publishes a job message to the queue."""
        if not self._channel:
            await self.connect()

        message_body = json.dumps({"job_id": job_id, "payload": payload}).encode(
            "utf-8"
        )
        message = aio_pika.Message(
            body=message_body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT
        )
        await self._channel.default_exchange.publish(
            message, routing_key=self.queue_name
        )

    async def close(self):
        if self._connection:
            await self._connection.close()


publisher = RabbitMQPublisher()
