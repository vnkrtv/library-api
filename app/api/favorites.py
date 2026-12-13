"""A private reading list. Other users' entries return 404."""

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, Limit, Offset, Session
from app.models.entities import Book, Favorite
from app.schemas.dto import (
    FavoriteCreate,
    FavoriteOut,
    FavoritePatch,
    Page,
    Status,
)
from app.services.common import commit, get_or_404, paginate

router = APIRouter(prefix="/favorites", tags=["Reading list"])


async def owned_favorite(session, user, favorite_id):
    favorite = await session.scalar(
        select(Favorite).where(
            Favorite.id == favorite_id, Favorite.user_id == user.id
        )
    )
    if favorite is None:
        raise HTTPException(404, "Favorite not found")
    return favorite


@router.get("", response_model=Page[FavoriteOut])
async def list_favorites(
    user: CurrentUser,
    session: Session,
    status: Status | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    stmt = select(Favorite).where(Favorite.user_id == user.id)
    if status:
        stmt = stmt.where(Favorite.status == status)
    return await paginate(session, stmt.order_by(Favorite.id), limit, offset)


@router.post("", response_model=FavoriteOut, status_code=201)
async def add_favorite(
    data: FavoriteCreate,
    user: CurrentUser,
    session: Session,
):
    await get_or_404(session, Book, data.book_id)
    favorite = Favorite(**data.model_dump(), user_id=user.id)
    session.add(favorite)
    await commit(session)
    return favorite


@router.get("/{favorite_id}", response_model=FavoriteOut)
async def get_favorite(favorite_id: int, user: CurrentUser, session: Session):
    return await owned_favorite(session, user, favorite_id)


@router.patch("/{favorite_id}", response_model=FavoriteOut)
async def update_favorite(
    favorite_id: int,
    data: FavoritePatch,
    user: CurrentUser,
    session: Session,
):
    favorite = await owned_favorite(session, user, favorite_id)
    favorite.status = data.status
    await commit(session)
    return favorite


@router.delete("/{favorite_id}", status_code=204)
async def delete_favorite(
    favorite_id: int, user: CurrentUser, session: Session
):
    favorite = await owned_favorite(session, user, favorite_id)
    await session.delete(favorite)
    await commit(session)
    return Response(status_code=204)
