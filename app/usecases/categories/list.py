"""List categories with application-level ownership rules."""

from app.schemas.base import Page
from app.schemas.categories import CategoryOut
from app.usecases.base import Usecase


class ListCategoriesUsecase(Usecase):
    async def __call__(
        self, limit: int = 20, offset: int = 0
    ) -> Page[CategoryOut]:
        page = await self.uow.categories.list(limit, offset)
        return Page[CategoryOut].model_validate(page)
