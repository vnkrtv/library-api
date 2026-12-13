"""Issue both tokens inside the surrounding authentication transaction."""

from datetime import timedelta

from app.core.security import access_token, hash_token, new_refresh_token
from app.models.base import utcnow
from app.schemas.auth import Tokens


async def issue_tokens(uow, user, settings) -> Tokens:
    token = new_refresh_token()
    await uow.refresh_sessions.create(
        token_hash=hash_token(token),
        user_id=user.id,
        expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
    )
    await uow.refresh_sessions.delete_expired(utcnow())
    return Tokens(
        access_token=access_token(user, settings), refresh_token=token
    )
