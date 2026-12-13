"""Catalog filtering, relation validation and derived ratings."""

from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.entities import Author, Book, Category, Review
from app.schemas.dto import BookOut


async def related_items(session, model, ids):
    items = list(
        (
            await session.scalars(
                select(model).where(model.id.in_(ids)).order_by(model.id)
            )
        ).all()
    )
    if len(items) != len(ids):
        raise HTTPException(422, f"Unknown {model.__tablename__} identifiers")
    return items


async def assign_relations(session, book, values):
    for field, attr, model in [
        ("author_ids", "authors", Author),
        ("category_ids", "categories", Category),
    ]:
        if field in values:
            setattr(
                book,
                attr,
                await related_items(session, model, values.pop(field)),
            )


async def book_outputs(session, books):
    """One aggregate query per page; ratings are not duplicated in storage."""
    if not books:
        return []
    rows = (
        await session.execute(
            select(
                Review.book_id, func.avg(Review.rating), func.count(Review.id)
            )
            .where(Review.book_id.in_([book.id for book in books]))
            .group_by(Review.book_id)
        )
    ).all()
    ratings = {book_id: (rating, count) for book_id, rating, count in rows}
    result = []
    for book in books:
        output = BookOut.model_validate(book)
        output.rating, output.review_count = ratings.get(book.id, (None, 0))
        result.append(output)
    return result


def catalog_query(title, author, category_id, year_from, year_to, sort):
    stmt = select(Book)
    # contains(autoescape=True) binds parameters and treats %/_ literally.
    if title:
        stmt = stmt.where(Book.title.contains(title, autoescape=True))
    if author:
        stmt = stmt.where(
            Book.authors.any(Author.name.contains(author, autoescape=True))
        )
    if category_id:
        stmt = stmt.where(Book.categories.any(Category.id == category_id))
    if year_from is not None:
        stmt = stmt.where(Book.year >= year_from)
    if year_to is not None:
        stmt = stmt.where(Book.year <= year_to)
    order = {
        "title": Book.title,
        "year": Book.year,
        "-year": Book.year.desc(),
        "id": Book.id,
    }[sort]
    return stmt.order_by(order, Book.id)
