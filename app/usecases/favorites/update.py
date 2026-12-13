"""Update favorites as a single application scenario."""

from app.models.users import User
from app.schemas.favorites import FavoriteOut, FavoritePatch
from app.usecases.base import Usecase


class UpdateFavoriteUsecase(Usecase):
    async def __call__(
        self, favorite_id: int, data: FavoritePatch, user: User
    ) -> FavoriteOut:
        async with self.uow:
            favorite = await self.uow.favorites.owned(user.id, favorite_id)
            await self.uow.favorites.update(favorite, data.model_dump())
            return FavoriteOut.model_validate(favorite)
