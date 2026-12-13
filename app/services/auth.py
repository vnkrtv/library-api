"""Refresh rotation is atomic, so a refresh token can be consumed only once."""

from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import delete

from app.core.security import access_token, hash_token, new_refresh_token
from app.models.entities import RefreshSession, User, utcnow
from app.schemas.dto import Tokens
from app.services.common import commit


async def issue_tokens(session, user, settings):
    token = new_refresh_token()
    session.add(
        RefreshSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
        )
    )
    # Expired sessions are not useful and should not accumulate indefinitely.
    await session.execute(
        delete(RefreshSession).where(RefreshSession.expires_at <= utcnow())
    )
    await commit(session)
    return Tokens(
        access_token=access_token(user, settings), refresh_token=token
    )


async def rotate_token(session, token, settings):
    result = await session.execute(
        delete(RefreshSession)
        .where(
            RefreshSession.token_hash == hash_token(token),
            RefreshSession.expires_at > utcnow(),
        )
        .returning(RefreshSession.user_id)
    )
    user_id = result.scalar_one_or_none()
    if user_id is None:
        raise HTTPException(401, "Invalid or expired refresh token")
    user = await session.get(User, user_id)
    return await issue_tokens(session, user, settings)
