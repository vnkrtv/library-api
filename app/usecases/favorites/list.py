"""List favorites as a single application scenario."""

from app.models.users import User
from app.schemas.base import Page, Status
from app.schemas.favorites import FavoriteOut
from app.usecases.base import Usecase


class ListFavoritesUsecase(Usecase):
    async def __call__(
        self,
        user: User,
        status: Status | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Page[FavoriteOut]:
        page = await self.uow.favorites.for_user(
            user.id, status, limit, offset
        )
        return Page[FavoriteOut].model_validate(page)
