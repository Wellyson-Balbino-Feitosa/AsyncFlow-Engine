import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.ext.asyncio import AsyncSession
import uuid

from api.main import app
from core.db import get_db_session
from core.rabbitmq import publisher


@pytest.fixture
def mock_db_session():
    """Mock database session."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def mock_publisher(mocker):
    """Mock the RabbitMQ publisher."""
    mock = AsyncMock()
    mocker.patch.object(publisher, "publish_job", new=mock)
    return mock


@pytest.fixture
def mock_job_data():
    return {
        "id": str(uuid.uuid4()),
        "payload": {"data": "test_data"},
        "status": "PENDING",
    }


@pytest.fixture
async def async_client(mock_db_session):
    """Provides an async test client for the FastAPI app."""
    # Override the database dependency
    app.dependency_overrides[get_db_session] = lambda: mock_db_session

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()
