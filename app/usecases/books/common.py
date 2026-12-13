"""Shared relation validation and conversion to book output DTOs."""

from collections.abc import Sequence
from typing import cast

from app.core.exceptions import InvalidInput
from app.infra.database.uow import UnitOfWork
from app.models.books import Book
from app.schemas.books import BookOut


async def resolve_relations(
    uow: UnitOfWork, values: dict[str, object]
) -> dict[str, object]:
    values = values.copy()
    for field, attr, crud in [
        ("author_ids", "authors", uow.authors),
        ("category_ids", "categories", uow.categories),
    ]:
        if field in values:
            ids = cast(list[int], values.pop(field))
            items = await crud.get_many(ids)
            if len(items) != len(ids):
                raise InvalidInput(f"Unknown {attr} identifiers")
            values[attr] = items
    return values


async def book_outputs(
    uow: UnitOfWork, books: Sequence[Book]
) -> list[BookOut]:
    if not books:
        return []
    ratings = await uow.books.ratings([book.id for book in books])
    outputs = []
    for book in books:
        output = BookOut.model_validate(book)
        rating, count = ratings.get(book.id, (None, 0))
        output.rating = float(rating) if rating is not None else None
        output.review_count = count
        outputs.append(output)
    return outputs
