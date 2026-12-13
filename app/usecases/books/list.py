"""Validate the publication period and search the catalog."""

from app.core.exceptions import InvalidInput
from app.schemas.base import Page
from app.schemas.books import BookOut
from app.usecases.base import Usecase
from app.usecases.books.common import book_outputs


class ListBooksUsecase(Usecase):
    async def __call__(
        self,
        *,
        title=None,
        author=None,
        category_id=None,
        year_from=None,
        year_to=None,
        sort="title",
        limit=20,
        offset=0,
    ) -> Page[BookOut]:
        if (
            year_from is not None
            and year_to is not None
            and year_from > year_to
        ):
            raise InvalidInput("year_from must not exceed year_to")
        page = await self.uow.books.search(
            title=title,
            author=author,
            category_id=category_id,
            year_from=year_from,
            year_to=year_to,
            sort=sort,
            limit=limit,
            offset=offset,
        )
        page["items"] = await book_outputs(self.uow, page["items"])
        return Page[BookOut].model_validate(page)
