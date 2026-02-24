import pytest
from unittest.mock import MagicMock
from core.models import JobStatus
from worker.tasks import process_job_payload


@pytest.fixture
def mock_job(mock_job_data):
    class MockJob:
        id = mock_job_data["id"]
        status = JobStatus(mock_job_data["status"])
        payload = mock_job_data["payload"]
        error_message = None
        result = None

    return MockJob()


@pytest.mark.asyncio
async def test_process_job_success(mock_job, mock_db_session, mocker):
    """Test standard job processing."""
    # Setup mock
    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_job
    mock_db_session.execute.return_value = mock_result

    # Run payload with small mock delay
    mock_job.payload = {"data": "hello", "processing_time": 0.01}
    await process_job_payload(mock_job.id, mock_job.payload, mock_db_session)

    # Assert state transitions
    assert mock_job.status == JobStatus.COMPLETED
    assert mock_job.result["transformed_data"] == "olleh"
    assert mock_job.result["original_data"] == "hello"

    # Commits twice: 1 for PROCESSING, 1 for COMPLETED
    assert mock_db_session.commit.call_count == 2


@pytest.mark.asyncio
async def test_process_job_not_found(mock_db_session, mocker):
    """Test processing when job is not found."""
    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = None
    mock_db_session.execute.return_value = mock_result

    await process_job_payload("invalid_id", {}, mock_db_session)

    assert mock_db_session.commit.call_count == 0


@pytest.mark.asyncio
async def test_process_job_idempotency(mock_job, mock_db_session, mocker):
    """Test idempotency: Ignore if already completed/processing."""
    mock_job.status = JobStatus.COMPLETED

    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_job
    mock_db_session.execute.return_value = mock_result

    await process_job_payload(mock_job.id, mock_job.payload, mock_db_session)

    # Shouldn't commit anything if state isn't PENDING
    assert mock_db_session.commit.call_count == 0


@pytest.mark.asyncio
async def test_process_job_failure(mock_job, mock_db_session, mocker):
    """Test job error handling."""
    mock_result = mocker.MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_job
    mock_db_session.execute.return_value = mock_result

    # Inject a failure in asyncio.sleep to trigger exception
    mocker.patch("asyncio.sleep", side_effect=Exception("Processing failed"))

    with pytest.raises(Exception):
        await process_job_payload(mock_job.id, mock_job.payload, mock_db_session)

    assert mock_job.status == JobStatus.FAILED
    assert "Processing failed" in mock_job.error_message
    assert mock_db_session.commit.call_count == 2
