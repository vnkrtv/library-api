"""Update authors with application-level ownership rules."""

from app.models.users import User
from app.schemas.authors import AuthorOut, AuthorPatch
from app.usecases.base import Usecase, require_owner


class UpdateAuthorUsecase(Usecase):
    async def __call__(
        self, item_id: int, data: AuthorPatch, user: User
    ) -> AuthorOut:
        async with self.uow:
            item = await self.uow.authors.get(item_id)
            require_owner(item, user)
            await self.uow.authors.update(
                item, data.model_dump(exclude_unset=True)
            )
            return AuthorOut.model_validate(item)
