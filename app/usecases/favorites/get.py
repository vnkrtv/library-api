"""Get favorites as a single application scenario."""

from app.models.users import User
from app.schemas.favorites import FavoriteOut
from app.usecases.base import Usecase


class GetFavoriteUsecase(Usecase):
    async def __call__(self, favorite_id: int, user: User) -> FavoriteOut:
        favorite = await self.uow.favorites.owned(user.id, favorite_id)
        return FavoriteOut.model_validate(favorite)
