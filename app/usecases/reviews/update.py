"""Update reviews as a single application scenario."""

from app.models.users import User
from app.schemas.reviews import ReviewOut, ReviewPatch
from app.usecases.base import Usecase, require_owner


class UpdateReviewUsecase(Usecase):
    async def __call__(
        self, review_id: int, data: ReviewPatch, user: User
    ) -> ReviewOut:
        async with self.uow:
            review = await self.uow.reviews.get(review_id)
            require_owner(review, user, "user_id")
            await self.uow.reviews.update(
                review, data.model_dump(exclude_unset=True)
            )
            return ReviewOut.model_validate(review)
