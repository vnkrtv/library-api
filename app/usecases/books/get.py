"""Read a book with its derived rating."""

from app.schemas.books import BookOut
from app.usecases.base import Usecase
from app.usecases.books.common import book_outputs


class GetBookUsecase(Usecase):
    async def __call__(self, book_id: int) -> BookOut:
        book = await self.uow.books.get(book_id)
        return (await book_outputs(self.uow, [book]))[0]
