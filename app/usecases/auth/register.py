"""Register a reader, persisting only an Argon2 password hash."""

import asyncio

from app.core.security import password_hasher
from app.schemas.auth import Register, UserOut
from app.usecases.base import Usecase


class RegisterUsecase(Usecase):
    async def __call__(self, data: Register) -> UserOut:
        password_hash = await asyncio.to_thread(
            password_hasher.hash, data.password
        )
        async with self.uow:
            user = await self.uow.users.create(
                **data.model_dump(exclude={"password"}),
                password_hash=password_hash,
            )
            return UserOut.model_validate(user)
