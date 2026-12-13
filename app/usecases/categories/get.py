"""Get categories with application-level ownership rules."""

from app.schemas.categories import CategoryOut
from app.usecases.base import Usecase


class GetCategoryUsecase(Usecase):
    async def __call__(self, item_id: int) -> CategoryOut:
        item = await self.uow.categories.get(item_id)
        return CategoryOut.model_validate(item)
