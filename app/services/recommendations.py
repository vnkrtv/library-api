"""Deterministic content-based recommendations, computed in SQL."""

from sqlalchemy import func, select

from app.models.entities import (
    Book,
    Favorite,
    Review,
    book_authors,
    book_categories,
)
from app.schemas.dto import Recommendation
from app.services.books import book_outputs


async def recommend(session, user_id, limit):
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
    score = (2 * author_score + category_score).label("score")
    rating = (
        select(func.avg(Review.rating))
        .where(Review.book_id == Book.id)
        .correlate(Book)
        .scalar_subquery()
    )
    existing = select(Favorite.book_id).where(Favorite.user_id == user_id)
    rows = (
        await session.execute(
            select(Book, score)
            .where(Book.id.not_in(existing))
            .order_by(score.desc(), func.coalesce(rating, 0).desc(), Book.id)
            .limit(limit)
        )
    ).all()
    outputs = await book_outputs(session, [book for book, _ in rows])
    return [
        Recommendation(
            book=book,
            score=score,
            reason=(
                "Совпадают авторы или категории прочитанных книг"
                if score
                else "Популярное в каталоге; совпадений пока нет"
            ),
        )
        for book, (_, score) in zip(outputs, rows, strict=True)
    ]
