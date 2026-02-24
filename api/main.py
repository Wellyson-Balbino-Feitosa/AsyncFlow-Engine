from fastapi import FastAPI
from contextlib import asynccontextmanager
from core.config import settings
from core.db import engine
from core.models import Base
from core.rabbitmq import publisher
from api.routers import jobs


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create DB tables if they don't exist (useful for dev, normally use Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Connect to RabbitMQ eagerly to fail fast if broker is down
    await publisher.connect()
    print("Startup: Connected to Database and Message Broker")
    yield
    # Shutdown gracefully
    await publisher.close()
    await engine.dispose()
    print("Shutdown: Gracefully closed connections")


app = FastAPI(title=settings.API_TITLE, version=settings.API_VERSION, lifespan=lifespan)

# Include Routers
app.include_router(jobs.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
