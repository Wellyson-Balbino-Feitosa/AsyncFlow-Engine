from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from core.config import settings

# Create the async engine
engine = create_async_engine(
    settings.DATABASE_URI, echo=False, future=True, pool_size=20, max_overflow=10
)

# Create a customized Session class
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db_session() -> AsyncSession:  # type: ignore
    """Dependency for providing a database session."""
    async with AsyncSessionLocal() as session:
        yield session
