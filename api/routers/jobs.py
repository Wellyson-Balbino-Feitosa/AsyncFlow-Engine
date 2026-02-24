from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Any

from core.db import get_db_session
from core.models import Job, JobStatus
from core.rabbitmq import publisher

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class JobCreateRequest(BaseModel):
    payload: dict[str, Any]


class JobResponse(BaseModel):
    id: str
    status: JobStatus
    payload: dict[str, Any]
    error_message: str | None = None
    result: dict[str, Any] | None = None

    class Config:
        orm_mode = True


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    request: JobCreateRequest, db: AsyncSession = Depends(get_db_session)
):
    """Submits a new job to the engine for asynchronous processing."""
    # 1. Save new job in database as PENDING
    new_job = Job(payload=request.payload, status=JobStatus.PENDING)
    db.add(new_job)
    await db.commit()
    await db.refresh(new_job)

    # 2. Publish message to RabbitMQ
    try:
        await publisher.publish_job(job_id=new_job.id, payload=new_job.payload)
    except Exception as e:
        # If publishing fails, mark job as FAILED
        new_job.status = JobStatus.FAILED
        new_job.error_message = f"Failed to publish to broker: {str(e)}"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not enqueue job. Check broker connection.",
        )

    return new_job


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db_session)):
    """Retrieves the current state and result of a job."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Job not found"
        )

    return job
