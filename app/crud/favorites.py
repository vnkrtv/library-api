"""Reading list queries always constrain by the current owner."""

from sqlalchemy import select

from app.core.exceptions import NotFound
from app.crud.base import BaseCRUD, PageResult
from app.models.favorites import Favorite


class FavoriteCRUD(BaseCRUD[Favorite]):
    model = Favorite

    async def owned(self, user_id: int, favorite_id: int) -> Favorite:
        favorite = await self.session.scalar(
            select(Favorite).where(
                Favorite.id == favorite_id, Favorite.user_id == user_id
            )
        )
        if favorite is None:
            raise NotFound("Favorite not found")
        return favorite

    async def for_user(
        self, user_id: int, status: str | None, limit: int, offset: int
    ) -> PageResult[Favorite]:
        stmt = select(Favorite).where(Favorite.user_id == user_id)
        if status:
            stmt = stmt.where(Favorite.status == status)
        return await self.paginate(stmt.order_by(Favorite.id), limit, offset)
