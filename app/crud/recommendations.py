"""SQL ranking of unread candidates using caller-provided author weight."""

from collections.abc import Sequence

from sqlalchemy import Row, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Book, Favorite, Review, book_authors, book_categories


class RecommendationCRUD:
    def __init__(self, session: AsyncSession) -> None:
        self.session: AsyncSession = session

    async def candidates(
        self, user_id: int, limit: int, author_weight: int
    ) -> Sequence[Row[tuple[Book, int]]]:
        read_books = select(Favorite.book_id).where(
            Favorite.user_id == user_id, Favorite.status == "read"
        )
        known_authors = select(book_authors.c.author_id).where(
            book_authors.c.book_id.in_(read_books)
        )
        known_categories = select(book_categories.c.category_id).where(
            book_categories.c.book_id.in_(read_books)
        )
        author_score = (
            select(func.count())
            .where(
                book_authors.c.book_id == Book.id,
                book_authors.c.author_id.in_(known_authors),
            )
            .correlate(Book)
            .scalar_subquery()
        )
        category_score = (
            select(func.count())
            .where(
                book_categories.c.book_id == Book.id,
                book_categories.c.category_id.in_(known_categories),
            )
            .correlate(Book)
            .scalar_subquery()
        )
        score = (author_weight * author_score + category_score).label("score")
        rating = (
            select(func.avg(Review.rating))
            .where(Review.book_id == Book.id)
            .correlate(Book)
            .scalar_subquery()
        )
        existing = select(Favorite.book_id).where(Favorite.user_id == user_id)
        rows = (
            await self.session.execute(
                select(Book, score)
                .where(Book.id.not_in(existing))
                .order_by(
                    score.desc(), func.coalesce(rating, 0).desc(), Book.id
                )
                .limit(limit)
            )
        ).all()
        return rows
