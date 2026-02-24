import pytest
from unittest.mock import ANY
from core.models import JobStatus


@pytest.mark.asyncio
async def test_health_check(async_client):
    """Test health check endpoint."""
    response = await async_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_job_success(async_client, mock_db_session, mock_publisher):
    """Test creating a job successfully."""
    import uuid

    def mock_add(job):
        if not getattr(job, "id", None):
            job.id = str(uuid.uuid4())

    mock_db_session.add.side_effect = mock_add
    mock_db_session.commit.return_value = None
    mock_db_session.refresh.return_value = None

    payload = {"payload": {"test_key": "test_value"}}
    response = await async_client.post("/jobs/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["status"] == JobStatus.PENDING.value
    assert data["payload"] == {"test_key": "test_value"}

    # Verify RabbitMQ publishing was called
    mock_publisher.assert_called_once_with(job_id=data["id"], payload=data["payload"])

    # Verify DB commit was called
    assert mock_db_session.add.call_count == 1
    assert mock_db_session.commit.call_count == 1


@pytest.mark.asyncio
async def test_create_job_broker_failure(async_client, mock_db_session, mock_publisher):
    """Test job creation when broker fails."""
    # Simulate a broker failure
    mock_publisher.side_effect = Exception("RabbitMQ is down")

    payload = {"payload": {"test_key": "test_value"}}
    response = await async_client.post("/jobs/", json=payload)

    # Should return an error related to the broker
    assert response.status_code == 500
    assert "Could not enqueue job" in response.json()["detail"]

    # Ensure job state was updated in DB after failure
    assert (
        mock_db_session.commit.call_count == 2
    )  # 1st to add, 2nd to update status to FAILED


@pytest.mark.asyncio
async def test_get_job_status_found(
    async_client, mock_db_session, mock_job_data, mocker
):
    """Test fetching job status when it exists."""

    # Mocking sqlalchemy scalar_one_or_none
    class MockJob:
        id = mock_job_data["id"]
        status = mock_job_data["status"]
        payload = mock_job_data["payload"]
        error_message = None
        result = None

    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = MockJob()
    mock_db_session.execute.return_value = mock_result

    response = await async_client.get(f"/jobs/{mock_job_data['id']}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == mock_job_data["id"]
    assert data["status"] == mock_job_data["status"]


@pytest.mark.asyncio
async def test_get_job_status_not_found(async_client, mock_db_session, mocker):
    """Test fetching job status when it doesn't exist."""
    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    response = await async_client.get("/jobs/invalid_id")

    assert response.status_code == 404
    assert response.json()["detail"] == "Job not found"


@pytest.mark.asyncio
async def test_create_job_validation_error(async_client):
    """Test job creation fails with invalid payload."""
    # Missing 'payload' top level key
    payload = {"invalid_field": "test_value"}
    response = await async_client.post("/jobs/", json=payload)

    assert response.status_code == 422
