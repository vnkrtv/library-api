"""Atomic refresh-token consumption within the caller's transaction."""

from datetime import datetime

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.users import RefreshSession


class RefreshSessionCRUD:
    def __init__(self, session: AsyncSession) -> None:
        self.session: AsyncSession = session

    async def create(
        self, token_hash: str, user_id: int, expires_at: datetime
    ) -> None:
        self.session.add(
            RefreshSession(
                token_hash=token_hash, user_id=user_id, expires_at=expires_at
            )
        )
        await self.session.flush()

    async def consume(self, token_hash: str, now: datetime) -> int | None:
        result = await self.session.execute(
            delete(RefreshSession)
            .where(
                RefreshSession.token_hash == token_hash,
                RefreshSession.expires_at > now,
            )
            .returning(RefreshSession.user_id)
        )
        return result.scalar_one_or_none()

    async def delete_expired(self, now: datetime) -> None:
        await self.session.execute(
            delete(RefreshSession).where(RefreshSession.expires_at <= now)
        )

    async def revoke_user(self, user_id: int) -> None:
        await self.session.execute(
            delete(RefreshSession).where(RefreshSession.user_id == user_id)
        )
