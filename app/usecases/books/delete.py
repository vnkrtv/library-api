"""Remove an owner's book; database cascades remove dependent records."""

from app.models.users import User
from app.usecases.base import Usecase, require_owner


class DeleteBookUsecase(Usecase):
    async def __call__(self, book_id: int, user: User) -> None:
        async with self.uow:
            book = await self.uow.books.get(book_id)
            require_owner(book, user)
            await self.uow.books.delete(book)
