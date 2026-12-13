"""Consume and replace a refresh token in a single transaction."""

from app.core.exceptions import AuthenticationError
from app.core.security import hash_token
from app.models.base import utcnow
from app.schemas.auth import Tokens
from app.usecases.auth.common import issue_tokens
from app.usecases.base import AuthUsecase


class RefreshTokensUsecase(AuthUsecase):
    async def __call__(self, token: str) -> Tokens:
        async with self.uow:
            user_id = await self.uow.refresh_sessions.consume(
                hash_token(token), utcnow()
            )
            if user_id is None:
                raise AuthenticationError("Invalid or expired refresh token")
            user = await self.uow.users.get(user_id)
            return await issue_tokens(self.uow, user, self.settings)
