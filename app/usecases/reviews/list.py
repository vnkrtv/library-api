"""List reviews as a single application scenario."""

from app.schemas.base import Page
from app.schemas.reviews import ReviewOut
from app.usecases.base import Usecase


class ListReviewsUsecase(Usecase):
    async def __call__(
        self, book_id: int, limit: int = 20, offset: int = 0
    ) -> Page[ReviewOut]:
        await self.uow.books.get(book_id)
        page = await self.uow.reviews.for_book(book_id, limit, offset)
        return Page[ReviewOut].model_validate(page)
