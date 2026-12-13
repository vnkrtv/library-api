"""Update only the owner's book, atomically with relation changes."""

from app.models.users import User
from app.schemas.books import BookOut, BookPatch
from app.usecases.base import Usecase, require_owner
from app.usecases.books.common import book_outputs, resolve_relations


class UpdateBookUsecase(Usecase):
    async def __call__(
        self, book_id: int, data: BookPatch, user: User
    ) -> BookOut:
        async with self.uow:
            book = await self.uow.books.get(book_id)
            require_owner(book, user)
            values = await resolve_relations(
                self.uow, data.model_dump(exclude_unset=True)
            )
            await self.uow.books.update(book, values)
            return (await book_outputs(self.uow, [book]))[0]
