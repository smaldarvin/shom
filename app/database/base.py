from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from app.core.config import settings
from app.core.logger import log


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self):
        self.engine = None
        self.session_factory = None
    
    async def connect(self):
        try:
            self.engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
            self.session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
            )
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            log.info("✅ Database connected")
        except Exception as e:
            log.error(f"❌ Database error: {e}")
            raise
    
    async def disconnect(self):
        if self.engine:
            await self.engine.dispose()
    
    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        session = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


db = Database()
