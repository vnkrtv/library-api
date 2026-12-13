"""List authors with application-level ownership rules."""

from app.schemas.authors import AuthorOut
from app.schemas.base import Page
from app.usecases.base import Usecase


class ListAuthorsUsecase(Usecase):
    async def __call__(
        self, limit: int = 20, offset: int = 0
    ) -> Page[AuthorOut]:
        page = await self.uow.authors.list(limit, offset)
        return Page[AuthorOut].model_validate(page)
