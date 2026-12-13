"""Database readiness query."""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class HealthCRUD:
    def __init__(self, session: AsyncSession) -> None:
        self.session: AsyncSession = session

    async def check(self) -> None:
        await self.session.execute(text("SELECT 1"))
