"""User lookup and atomic password updates."""

from sqlalchemy import select, update

from app.crud.base import BaseCRUD
from app.models.users import User


class UserCRUD(BaseCRUD[User]):
    model = User

    async def find(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def by_username(self, username: str) -> User | None:
        return await self.session.scalar(
            select(User).where(User.username == username)
        )

    async def change_password(self, user: User, new_hash: str) -> bool:
        # Compare-and-swap rejects concurrent changes using the old hash.
        result = await self.session.execute(
            update(User)
            .where(
                User.id == user.id, User.password_hash == user.password_hash
            )
            .values(
                password_hash=new_hash, token_version=User.token_version + 1
            )
        )
        return result.rowcount == 1
