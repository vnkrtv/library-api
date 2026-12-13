"""One explicit transaction per mutating use case, shared by its CRUDs."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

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
    def __init__(self, session: AsyncSession):
        self._session = session
        self.health = HealthCRUD(session)
        self.users = UserCRUD(session)
        self.refresh_sessions = RefreshSessionCRUD(session)
        self.authors = AuthorCRUD(session)
        self.categories = CategoryCRUD(session)
        self.books = BookCRUD(session)
        self.favorites = FavoriteCRUD(session)
        self.reviews = ReviewCRUD(session)
        self.recommendations = RecommendationCRUD(session)

    async def __aenter__(self):
        # SQLAlchemy autobegin may already have started the transaction during
        # authentication. It is the same request session, not a nested one.
        return self

    async def __aexit__(self, exc_type, exc, traceback):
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
