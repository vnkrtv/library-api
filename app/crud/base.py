"""Database operations never commit: the use case owns the transaction."""

from typing import Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from typing_extensions import TypedDict

from app.core.exceptions import NotFound
from app.models.base import Base

Model = TypeVar("Model", bound=Base)


class PageResult(TypedDict, Generic[Model]):
    items: list[Model]
    total: int
    limit: int
    offset: int


class BaseCRUD(Generic[Model]):
    model: type[Model]

    def __init__(self, session: AsyncSession) -> None:
        self.session: AsyncSession = session

    async def get(self, item_id: int) -> Model:
        item = await self.session.get(self.model, item_id)
        if item is None:
            raise NotFound("Resource not found")
        return item

    async def get_many(self, ids: list[int]) -> list[Model]:
        return list(
            (
                await self.session.scalars(
                    select(self.model)
                    .where(self.model.id.in_(ids))
                    .order_by(self.model.id)
                )
            ).all()
        )

    async def create(self, **values: object) -> Model:
        item = self.model(**values)
        self.session.add(item)
        await self.session.flush()
        return item

    async def update(self, item: Model, values: dict[str, object]) -> Model:
        for key, value in values.items():
            setattr(item, key, value)
        await self.session.flush()
        return item

    async def delete(self, item: Model) -> None:
        await self.session.delete(item)
        await self.session.flush()

    async def list(self, limit: int, offset: int) -> PageResult[Model]:
        return await self.paginate(
            select(self.model).order_by(self.model.id), limit, offset
        )

    async def paginate(
        self, statement: Select[tuple[Model]], limit: int, offset: int
    ) -> PageResult[Model]:
        total = await self.session.scalar(
            select(func.count()).select_from(
                statement.order_by(None).subquery()
            )
        )
        items = list(
            (
                await self.session.scalars(
                    statement.limit(limit).offset(offset)
                )
            ).all()
        )
        return {
            "items": items,
            "total": total or 0,
            "limit": limit,
            "offset": offset,
        }
