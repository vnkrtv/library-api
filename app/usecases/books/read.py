"""Return the optional original text when the catalog contains it."""

from app.core.exceptions import NotFound
from app.schemas.books import BookContent
from app.usecases.base import Usecase


class ReadBookUsecase(Usecase):
    async def __call__(self, book_id: int) -> BookContent:
        book = await self.uow.books.get(book_id)
        if not book.content:
            raise NotFound("This book has no text available")
        return BookContent(book_id=book.id, content=book.content)
