"""Delete categories with application-level ownership rules."""

from app.models.users import User
from app.usecases.base import Usecase, require_owner


class DeleteCategoryUsecase(Usecase):
    async def __call__(self, item_id: int, user: User) -> None:
        async with self.uow:
            item = await self.uow.categories.get(item_id)
            require_owner(item, user)
            await self.uow.categories.delete(item)
