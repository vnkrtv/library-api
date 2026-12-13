"""Shared relation validation and conversion to book output DTOs."""

from app.core.exceptions import InvalidInput
from app.schemas.books import BookOut


async def resolve_relations(uow, values: dict) -> dict:
    values = values.copy()
    for field, attr, crud in [
        ("author_ids", "authors", uow.authors),
        ("category_ids", "categories", uow.categories),
    ]:
        if field in values:
            ids = values.pop(field)
            items = await crud.get_many(ids)
            if len(items) != len(ids):
                raise InvalidInput(f"Unknown {attr} identifiers")
            values[attr] = items
    return values


async def book_outputs(uow, books) -> list[BookOut]:
    if not books:
        return []
    ratings = await uow.books.ratings([book.id for book in books])
    outputs = []
    for book in books:
        output = BookOut.model_validate(book)
        output.rating, output.review_count = ratings.get(book.id, (None, 0))
        outputs.append(output)
    return outputs
