"""One cached session and UnitOfWork per HTTP request."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.infra.database.uow import UnitOfWork
from app.infra.redis.rate_limit import LoginLimiter


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    # Closing the session rolls back any read-only or unfinished transaction.
    async with request.app.state.sessions() as session:
        yield session


Session = Annotated[AsyncSession, Depends(get_session)]


def get_uow(session: Session) -> UnitOfWork:
    return UnitOfWork(session)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_limiter(request: Request) -> LoginLimiter:
    return request.app.state.limiter


Uow = Annotated[UnitOfWork, Depends(get_uow)]
AppSettings = Annotated[Settings, Depends(get_settings)]
Limiter = Annotated[LoginLimiter, Depends(get_limiter)]
