"""Get reviews as a single application scenario."""

from app.schemas.reviews import ReviewOut
from app.usecases.base import Usecase


class GetReviewUsecase(Usecase):
    async def __call__(self, review_id: int) -> ReviewOut:
        review = await self.uow.reviews.get(review_id)
        return ReviewOut.model_validate(review)
