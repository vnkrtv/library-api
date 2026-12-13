"""Review persistence and paginated book reviews."""

from sqlalchemy import select

from app.crud.base import BaseCRUD
from app.models.reviews import Review


class ReviewCRUD(BaseCRUD[Review]):
    model = Review

    async def for_book(self, book_id, limit, offset) -> dict:
        return await self.paginate(
            select(Review)
            .where(Review.book_id == book_id)
            .order_by(Review.id),
            limit,
            offset,
        )
