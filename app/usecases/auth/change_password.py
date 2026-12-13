"""Change the password and revoke every session in one transaction."""

import asyncio

from app.core.exceptions import BadRequest, Conflict, InvalidInput
from app.core.security import password_hasher
from app.models.users import User
from app.schemas.auth import PasswordChange
from app.usecases.base import Usecase


class ChangePasswordUsecase(Usecase):
    async def __call__(self, data: PasswordChange, user: User) -> None:
        valid = await asyncio.to_thread(
            password_hasher.verify, data.old_password, user.password_hash
        )
        if not valid:
            raise BadRequest("Incorrect old password")
        if data.old_password == data.new_password:
            raise InvalidInput("New password must differ")
        new_hash = await asyncio.to_thread(
            password_hasher.hash, data.new_password
        )
        async with self.uow:
            if not await self.uow.users.change_password(user, new_hash):
                raise Conflict("Password changed concurrently; sign in again")
            await self.uow.refresh_sessions.revoke_user(user.id)
