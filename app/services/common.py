"""Small shared database operations; no dynamically assembled SQL."""

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError


async def get_or_404(session, model, item_id):
    item = await session.get(model, item_id)
    if item is None:
        raise HTTPException(404, "Resource not found")
    return item


def require_owner(item, user, field="owner_id"):
    if getattr(item, field) != user.id:
        raise HTTPException(403, "Only the owner can modify this resource")


async def commit(session):
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            409, "Duplicate resource or resource is still referenced"
        ) from exc


async def paginate(session, statement, limit, offset):
    total = await session.scalar(
        select(func.count()).select_from(statement.order_by(None).subquery())
    )
    items = list(
        (await session.scalars(statement.limit(limit).offset(offset))).all()
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}
