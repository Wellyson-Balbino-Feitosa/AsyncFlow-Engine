import asyncio
import json
import signal
import sys
import aio_pika
from core.config import settings
from core.db import AsyncSessionLocal, engine
from worker.tasks import process_job_payload
from core.rabbitmq import get_rabbitmq_connection


async def worker_main():
    """Main daemon loop for the async worker."""
    print("Starting worker initialization...")
    connection = await get_rabbitmq_connection()
    channel = await connection.channel()

    # Pre-fetch count to limit how many unacknowledged messages this worker holds
    await channel.set_qos(prefetch_count=10)

    queue = await channel.declare_queue(settings.RABBITMQ_QUEUE, durable=True)

    print(
        f"Worker connected to RabbitMQ. Waiting for messages on {settings.RABBITMQ_QUEUE}..."
    )

    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            async with message.process(ignore_processed=True):
                # Using ignore_processed=True allows manual ack/nack via message.process() context manager
                # However, entering the block auto-acks on exit if no exception, and nacks on exception.
                try:
                    body = json.loads(message.body.decode("utf-8"))
                    job_id = body.get("job_id")
                    payload = body.get("payload", {})

                    if not job_id:
                        print("Received message without job_id. Dropping.")
                        continue

                    print(f"Received message for job {job_id}")

                    # Use a new DB session per job
                    async with AsyncSessionLocal() as db_session:
                        await process_job_payload(job_id, payload, db_session)

                except Exception as e:
                    print(f"Critical error processing message: {e}")
                    # If we don't handle it here, context manager will auto-nack.
                    # Depending on policy, we might want to drop it instead.
                    # We will re-raise to let aio-pika nack and potentially requeue.


def handle_sigint(*args):
    print("\nReceived exit signal. Shutting down worker...")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    try:
        asyncio.run(worker_main())
    except KeyboardInterrupt:
        pass
