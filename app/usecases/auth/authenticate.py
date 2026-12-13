"""Resolve an access token independently of the HTTP authentication scheme."""

import jwt

from app.core.exceptions import InvalidAccessToken
from app.core.security import decode_access
from app.models.users import User
from app.usecases.base import AuthUsecase


class AuthenticateUsecase(AuthUsecase):
    async def __call__(self, token: str | None) -> User:
        unauthorized = InvalidAccessToken("Invalid or expired access token")
        if token is None:
            raise unauthorized
        try:
            payload = decode_access(token, self.settings)
            user_id = int(payload["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
            raise unauthorized from exc
        user = await self.uow.users.find(user_id)
        if (
            user is None
            or payload["type"] != "access"
            or payload["ver"] != user.token_version
        ):
            raise unauthorized
        return user
