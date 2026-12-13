"""Create reviews as a single application scenario."""

from app.models.users import User
from app.schemas.reviews import ReviewCreate, ReviewOut
from app.usecases.base import Usecase


class CreateReviewUsecase(Usecase):
    async def __call__(
        self, book_id: int, data: ReviewCreate, user: User
    ) -> ReviewOut:
        async with self.uow:
            await self.uow.books.get(book_id)
            review = await self.uow.reviews.create(
                **data.model_dump(), book_id=book_id, user_id=user.id
            )
            return ReviewOut.model_validate(review)
