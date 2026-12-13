"""Create favorites as a single application scenario."""

from app.schemas.favorites import FavoriteCreate, FavoriteOut
from app.usecases.base import Usecase


class CreateFavoriteUsecase(Usecase):
    async def __call__(self, data: FavoriteCreate, user) -> FavoriteOut:
        async with self.uow:
            await self.uow.books.get(data.book_id)
            favorite = await self.uow.favorites.create(
                **data.model_dump(), user_id=user.id
            )
            return FavoriteOut.model_validate(favorite)
