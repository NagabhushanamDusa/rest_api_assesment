"""
db/database.py — Database engine and session factory.

Key concepts for Python beginners:
  - AsyncEngine: the connection to MySQL (async means non-blocking)
  - AsyncSession: a single "conversation" with the DB (like a transaction)
  - get_db(): a FastAPI dependency — automatically gives a session to each request
               and closes it when the request is done (even on errors)
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Create the async engine — this is the MySQL connection pool
# pool_pre_ping=True: tests connection before using it (avoids stale connections)
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=False,  # Set to True to see SQL queries in console (useful for debugging)
)

# Session factory — call this to create a new session
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Keep objects usable after commit
)


class Base(DeclarativeBase):
    """Base class for all ORM models. All models must inherit from this."""
    pass


async def get_db():
    """
    FastAPI dependency that provides a database session per request.

    Usage in a route:
        async def my_route(db: AsyncSession = Depends(get_db)):
            ...

    The 'async with' block ensures the session is always closed,
    even if an exception occurs during the request.
    """
    async with AsyncSessionLocal() as session:
        yield session
