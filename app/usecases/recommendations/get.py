"""Rank books using the reader's history and explain each recommendation."""

from app.models.users import User
from app.schemas.recommendations import Recommendation
from app.usecases.base import Usecase
from app.usecases.books.common import book_outputs


class GetRecommendationsUsecase(Usecase):
    async def __call__(
        self, user: User, limit: int = 10
    ) -> list[Recommendation]:
        rows = await self.uow.recommendations.candidates(
            user_id=user.id, limit=limit, author_weight=2
        )
        outputs = await book_outputs(self.uow, [book for book, _ in rows])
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
