"""Validate the publication period and search the catalog."""

from typing import Literal

from app.core.exceptions import InvalidInput
from app.schemas.base import Page
from app.schemas.books import BookOut
from app.usecases.base import Usecase
from app.usecases.books.common import book_outputs


class ListBooksUsecase(Usecase):
    async def __call__(
        self,
        *,
        title: str | None = None,
        author: str | None = None,
        category_id: int | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        sort: Literal["title", "year", "-year", "id"] = "title",
        limit: int = 20,
        offset: int = 0,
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
        return Page[BookOut](
            items=await book_outputs(self.uow, page["items"]),
            total=page["total"],
            limit=page["limit"],
            offset=page["offset"],
        )
