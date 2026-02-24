import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from core.models import Job, JobStatus


async def process_job_payload(job_id: str, payload: dict, db: AsyncSession):
    """Business logic for processing a job.

    This simulates heavy asynchronous work such as video processing,
    external API calls, or complex data transformations.
    """
    # 1. Fetch job and confirm it's still pending (idempotency check)
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()

    if not job:
        print(f"[{job_id}] Job not found in database. Skipping.")
        return

    if job.status != JobStatus.PENDING:
        print(
            f"[{job_id}] Job already processed or processing ({job.status.value}). Skipping."
        )
        return

    # 2. Mark as processing
    job.status = JobStatus.PROCESSING
    await db.commit()
    print(f"[{job_id}] Started processing.")

    try:
        # 3. Simulate work based on payload
        sleep_time = payload.get("processing_time", 2)
        await asyncio.sleep(sleep_time)

        # Let's say we reverse a string or do some dict manipulation as "result"
        input_data = payload.get("data", "No data provided")
        processing_result = {
            "processed": True,
            "original_data": input_data,
            "transformed_data": str(input_data)[::-1],
            "time_taken_seconds": sleep_time,
        }

        # 4. Mark as completed
        job.status = JobStatus.COMPLETED
        job.result = processing_result
        await db.commit()
        print(f"[{job_id}] Completed successfully.")

    except Exception as e:
        # 5. Handle failures
        job.status = JobStatus.FAILED
        job.error_message = str(e)
        await db.commit()
        print(f"[{job_id}] Failed with error: {e}")
        raise  # Re-raise allows aio-pika to nack (if we want dead letter queues)
