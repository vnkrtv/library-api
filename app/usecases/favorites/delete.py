"""Delete favorites as a single application scenario."""

from app.models.users import User
from app.usecases.base import Usecase


class DeleteFavoriteUsecase(Usecase):
    async def __call__(self, favorite_id: int, user: User) -> None:
        async with self.uow:
            favorite = await self.uow.favorites.owned(user.id, favorite_id)
            await self.uow.favorites.delete(favorite)
