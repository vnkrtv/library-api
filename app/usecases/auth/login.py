"""Authenticate a password and create a refresh session."""

import asyncio

from app.core.exceptions import AuthenticationError
from app.core.security import DUMMY_HASH, password_hasher
from app.schemas.auth import Credentials, Tokens
from app.usecases.auth.common import issue_tokens
from app.usecases.base import AuthUsecase


class LoginUsecase(AuthUsecase):
    async def __call__(self, data: Credentials, identity: str) -> Tokens:
        await self.limiter.check(identity)
        async with self.uow:
            user = await self.uow.users.by_username(data.username)
            valid = await asyncio.to_thread(
                password_hasher.verify,
                data.password,
                user.password_hash if user else DUMMY_HASH,
            )
            if not valid or user is None:
                raise AuthenticationError("Incorrect username or password")
            return await issue_tokens(self.uow, user, self.settings)
