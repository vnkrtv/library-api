"""Update categories with application-level ownership rules."""

from app.models.users import User
from app.schemas.categories import CategoryCreate, CategoryOut
from app.usecases.base import Usecase, require_owner


class UpdateCategoryUsecase(Usecase):
    async def __call__(
        self, item_id: int, data: CategoryCreate, user: User
    ) -> CategoryOut:
        async with self.uow:
            item = await self.uow.categories.get(item_id)
            require_owner(item, user)
            await self.uow.categories.update(
                item, data.model_dump(exclude_unset=True)
            )
            return CategoryOut.model_validate(item)
