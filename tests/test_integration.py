import pytest
from core.models import JobStatus
from worker.tasks import process_job_payload
import uuid


@pytest.fixture
def mock_job_entity():
    """Mock integration entity."""

    class IntegrationMockJob:
        id = str(uuid.uuid4())
        status = JobStatus.PENDING
        payload = {"data": "integration", "processing_time": 0.01}
        error_message = None
        result = None

    return IntegrationMockJob()


@pytest.mark.asyncio
async def test_end_to_end_job_flow(
    async_client, mock_db_session, mock_publisher, mock_job_entity, mocker
):
    """Integration Test: API -> Queue -> Worker -> DB"""

    # -------------------------------------------------------------------
    # 1. Simulate API Job Submission
    # -------------------------------------------------------------------
    payload = {"payload": mock_job_entity.payload}

    def mock_add(job):
        if not getattr(job, "id", None):
            job.id = str(uuid.uuid4())

    mock_db_session.add.side_effect = mock_add

    # We patch SQLAlchemy scalar_one_or_none to return our shared mock entity
    # to simulate the database holding the state.
    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_job_entity
    mock_db_session.execute.return_value = mock_result

    response = await async_client.post("/jobs/", json=payload)
    assert response.status_code == 201

    data = response.json()
    job_id = data["id"]

    # Ensure Job is queued in RabbitMQ Mock
    mock_publisher.assert_called_with(job_id=job_id, payload=mock_job_entity.payload)

    # -------------------------------------------------------------------
    # 2. Simulate Worker Consuming Message
    # -------------------------------------------------------------------
    # Here we emulate what happens when `worker_main` yields the parsed message.
    # It passes the job_id and payload to process_job_payload

    # We set its ID to match what API generated if needed, but our mock_job_entity
    # already has an ID. We just need to make sure the mocked scalar returns it.
    mock_job_entity.id = job_id

    await process_job_payload(job_id, mock_job_entity.payload, mock_db_session)

    # -------------------------------------------------------------------
    # 3. Simulate Client Polling for Completion
    # -------------------------------------------------------------------
    poll_response = await async_client.get(f"/jobs/{job_id}")
    assert poll_response.status_code == 200

    poll_data = poll_response.json()
    assert poll_data["status"] == JobStatus.COMPLETED.value
    assert poll_data["result"]["transformed_data"] == "noitargetni"
