"""Create a book only after resolving all referenced catalog entries."""

from app.models.users import User
from app.schemas.books import BookCreate, BookOut
from app.usecases.base import Usecase
from app.usecases.books.common import book_outputs, resolve_relations


class CreateBookUsecase(Usecase):
    async def __call__(self, data: BookCreate, user: User) -> BookOut:
        async with self.uow:
            values = await resolve_relations(self.uow, data.model_dump())
            book = await self.uow.books.create(**values, owner_id=user.id)
            return (await book_outputs(self.uow, [book]))[0]
