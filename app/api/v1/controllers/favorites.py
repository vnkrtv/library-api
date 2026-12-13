"""HTTP adapter for favorites; all application rules live in use cases."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit, Offset
from app.schemas.base import Page, Status
from app.schemas.favorites import FavoriteCreate, FavoriteOut, FavoritePatch
from app.usecases.favorites.create import CreateFavoriteUsecase
from app.usecases.favorites.delete import DeleteFavoriteUsecase
from app.usecases.favorites.get import GetFavoriteUsecase
from app.usecases.favorites.list import ListFavoritesUsecase
from app.usecases.favorites.update import UpdateFavoriteUsecase

router = APIRouter(prefix="/favorites", tags=["Reading list"])


@router.get("", response_model=Page[FavoriteOut])
async def list_favorites(
    user: CurrentUser,
    usecase: Annotated[
        ListFavoritesUsecase, Depends(provide(ListFavoritesUsecase))
    ],
    status: Status | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[FavoriteOut]:
    return await usecase(user, status, limit, offset)


@router.post("", response_model=FavoriteOut, status_code=201)
async def add_favorite(
    data: FavoriteCreate,
    user: CurrentUser,
    usecase: Annotated[
        CreateFavoriteUsecase, Depends(provide(CreateFavoriteUsecase))
    ],
) -> FavoriteOut:
    return await usecase(data, user)


@router.get("/{favorite_id}", response_model=FavoriteOut)
async def get_favorite(
    favorite_id: int,
    user: CurrentUser,
    usecase: Annotated[
        GetFavoriteUsecase, Depends(provide(GetFavoriteUsecase))
    ],
) -> FavoriteOut:
    return await usecase(favorite_id, user)


@router.patch("/{favorite_id}", response_model=FavoriteOut)
async def update_favorite(
    favorite_id: int,
    data: FavoritePatch,
    user: CurrentUser,
    usecase: Annotated[
        UpdateFavoriteUsecase, Depends(provide(UpdateFavoriteUsecase))
    ],
) -> FavoriteOut:
    return await usecase(favorite_id, data, user)


@router.delete("/{favorite_id}", status_code=204)
async def delete_favorite(
    favorite_id: int,
    user: CurrentUser,
    usecase: Annotated[
        DeleteFavoriteUsecase, Depends(provide(DeleteFavoriteUsecase))
    ],
) -> Response:
    await usecase(favorite_id, user)
    return Response(status_code=204)
