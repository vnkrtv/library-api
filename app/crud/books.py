"""Book queries and rating aggregates, independent of HTTP and DTOs."""

from decimal import Decimal
from typing import Literal

from sqlalchemy import func, select

from app.crud.base import BaseCRUD, PageResult
from app.models import Author, Book, Category, Review


class BookCRUD(BaseCRUD[Book]):
    model = Book

    async def search(
        self,
        *,
        title: str | None,
        author: str | None,
        category_id: int | None,
        year_from: int | None,
        year_to: int | None,
        sort: Literal["title", "year", "-year", "id"],
        limit: int,
        offset: int,
    ) -> PageResult[Book]:
        stmt = select(Book)
        # Bound parameters plus escaping make % and _ literal characters.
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
        return await self.paginate(
            stmt.order_by(order, Book.id), limit, offset
        )

    async def ratings(
        self, book_ids: list[int]
    ) -> dict[int, tuple[Decimal, int]]:
        rows = (
            await self.session.execute(
                select(
                    Review.book_id,
                    func.avg(Review.rating),
                    func.count(Review.id),
                )
                .where(Review.book_id.in_(book_ids))
                .group_by(Review.book_id)
            )
        ).all()
        return {book_id: (rating, count) for book_id, rating, count in rows}
