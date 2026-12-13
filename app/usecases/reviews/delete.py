"""Delete reviews as a single application scenario."""

from app.models.users import User
from app.usecases.base import Usecase, require_owner


class DeleteReviewUsecase(Usecase):
    async def __call__(self, review_id: int, user: User) -> None:
        async with self.uow:
            review = await self.uow.reviews.get(review_id)
            require_owner(review, user, "user_id")
            await self.uow.reviews.delete(review)
