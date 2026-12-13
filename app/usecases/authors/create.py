"""Create authors with application-level ownership rules."""

from app.models.users import User
from app.schemas.authors import AuthorCreate, AuthorOut
from app.usecases.base import Usecase


class CreateAuthorUsecase(Usecase):
    async def __call__(self, data: AuthorCreate, user: User) -> AuthorOut:
        async with self.uow:
            item = await self.uow.authors.create(
                **data.model_dump(), owner_id=user.id
            )
            return AuthorOut.model_validate(item)
