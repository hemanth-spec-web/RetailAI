import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

os.makedirs('data', exist_ok=True)

# Determine engine parameters based on database dialect
is_sqlite = 'sqlite' in settings.DATABASE_URL

engine_kwargs = {
    "echo": False,
    "connect_args": {'check_same_thread': False} if is_sqlite else {},
}

if not is_sqlite:
    # Production PostgreSQL connection pooling & keepalive
    engine_kwargs.update({
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    })

engine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
