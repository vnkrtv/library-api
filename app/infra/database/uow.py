"""One explicit transaction per mutating use case, shared by its CRUDs."""

from types import TracebackType

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from typing_extensions import Self

from app.core.exceptions import Conflict
from app.crud.authors import AuthorCRUD
from app.crud.books import BookCRUD
from app.crud.categories import CategoryCRUD
from app.crud.favorites import FavoriteCRUD
from app.crud.health import HealthCRUD
from app.crud.recommendations import RecommendationCRUD
from app.crud.refresh_sessions import RefreshSessionCRUD
from app.crud.reviews import ReviewCRUD
from app.crud.users import UserCRUD


class UnitOfWork:
    def __init__(self, session: AsyncSession) -> None:
        self._session: AsyncSession = session
        self.health: HealthCRUD = HealthCRUD(session)
        self.users: UserCRUD = UserCRUD(session)
        self.refresh_sessions: RefreshSessionCRUD = RefreshSessionCRUD(session)
        self.authors: AuthorCRUD = AuthorCRUD(session)
        self.categories: CategoryCRUD = CategoryCRUD(session)
        self.books: BookCRUD = BookCRUD(session)
        self.favorites: FavoriteCRUD = FavoriteCRUD(session)
        self.reviews: ReviewCRUD = ReviewCRUD(session)
        self.recommendations: RecommendationCRUD = RecommendationCRUD(session)

    async def __aenter__(self) -> Self:
        # SQLAlchemy autobegin may already have started the transaction during
        # authentication. It is the same request session, not a nested one.
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if exc is not None:
            await self._session.rollback()
            if isinstance(exc, IntegrityError):
                raise self._conflict() from exc
            return False
        try:
            await self._session.commit()
        except IntegrityError as error:
            await self._session.rollback()
            raise self._conflict() from error
        except BaseException:
            await self._session.rollback()
            raise
        return False

    @staticmethod
    def _conflict() -> Conflict:
        return Conflict("Duplicate resource or resource is still referenced")
