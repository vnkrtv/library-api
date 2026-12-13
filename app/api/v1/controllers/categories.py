"""HTTP adapter for categories; all application rules live in use cases."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit, Offset
from app.schemas.base import Page
from app.schemas.categories import CategoryCreate, CategoryOut
from app.usecases.categories.create import CreateCategoryUsecase
from app.usecases.categories.delete import DeleteCategoryUsecase
from app.usecases.categories.get import GetCategoryUsecase
from app.usecases.categories.list import ListCategoriesUsecase
from app.usecases.categories.update import UpdateCategoryUsecase

router = APIRouter(tags=["Authors and categories"])


@router.get("/categories", response_model=Page[CategoryOut])
async def list_categories(
    usecase: Annotated[
        ListCategoriesUsecase, Depends(provide(ListCategoriesUsecase))
    ],
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[CategoryOut]:
    return await usecase(limit, offset)


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(
    data: CategoryCreate,
    user: CurrentUser,
    usecase: Annotated[
        CreateCategoryUsecase, Depends(provide(CreateCategoryUsecase))
    ],
) -> CategoryOut:
    return await usecase(data, user)


@router.get("/categories/{category_id}", response_model=CategoryOut)
async def get_category(
    category_id: int,
    usecase: Annotated[
        GetCategoryUsecase, Depends(provide(GetCategoryUsecase))
    ],
) -> CategoryOut:
    return await usecase(category_id)


@router.patch("/categories/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    data: CategoryCreate,
    user: CurrentUser,
    usecase: Annotated[
        UpdateCategoryUsecase, Depends(provide(UpdateCategoryUsecase))
    ],
) -> CategoryOut:
    return await usecase(category_id, data, user)


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(
    category_id: int,
    user: CurrentUser,
    usecase: Annotated[
        DeleteCategoryUsecase, Depends(provide(DeleteCategoryUsecase))
    ],
) -> Response:
    await usecase(category_id, user)
    return Response(status_code=204)
