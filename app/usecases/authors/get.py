"""Get authors with application-level ownership rules."""

from app.schemas.authors import AuthorOut
from app.usecases.base import Usecase


class GetAuthorUsecase(Usecase):
    async def __call__(self, item_id: int) -> AuthorOut:
        item = await self.uow.authors.get(item_id)
        return AuthorOut.model_validate(item)
