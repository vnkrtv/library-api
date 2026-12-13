"""Create categories with application-level ownership rules."""

from app.models.users import User
from app.schemas.categories import CategoryCreate, CategoryOut
from app.usecases.base import Usecase


class CreateCategoryUsecase(Usecase):
    async def __call__(self, data: CategoryCreate, user: User) -> CategoryOut:
        async with self.uow:
            item = await self.uow.categories.create(
                **data.model_dump(), owner_id=user.id
            )
            return CategoryOut.model_validate(item)
