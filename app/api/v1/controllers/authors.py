"""HTTP adapter for authors; all application rules live in use cases."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit, Offset
from app.schemas.authors import AuthorCreate, AuthorOut, AuthorPatch
from app.schemas.base import Page
from app.usecases.authors.create import CreateAuthorUsecase
from app.usecases.authors.delete import DeleteAuthorUsecase
from app.usecases.authors.get import GetAuthorUsecase
from app.usecases.authors.list import ListAuthorsUsecase
from app.usecases.authors.update import UpdateAuthorUsecase

router = APIRouter(tags=["Authors and categories"])


@router.get("/authors", response_model=Page[AuthorOut])
async def list_authors(
    usecase: Annotated[
        ListAuthorsUsecase, Depends(provide(ListAuthorsUsecase))
    ],
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[AuthorOut]:
    return await usecase(limit, offset)


@router.post("/authors", response_model=AuthorOut, status_code=201)
async def create_author(
    data: AuthorCreate,
    user: CurrentUser,
    usecase: Annotated[
        CreateAuthorUsecase, Depends(provide(CreateAuthorUsecase))
    ],
) -> AuthorOut:
    return await usecase(data, user)


@router.get("/authors/{author_id}", response_model=AuthorOut)
async def get_author(
    author_id: int,
    usecase: Annotated[GetAuthorUsecase, Depends(provide(GetAuthorUsecase))],
) -> AuthorOut:
    return await usecase(author_id)


@router.patch("/authors/{author_id}", response_model=AuthorOut)
async def update_author(
    author_id: int,
    data: AuthorPatch,
    user: CurrentUser,
    usecase: Annotated[
        UpdateAuthorUsecase, Depends(provide(UpdateAuthorUsecase))
    ],
) -> AuthorOut:
    return await usecase(author_id, data, user)


@router.delete("/authors/{author_id}", status_code=204)
async def delete_author(
    author_id: int,
    user: CurrentUser,
    usecase: Annotated[
        DeleteAuthorUsecase, Depends(provide(DeleteAuthorUsecase))
    ],
) -> Response:
    await usecase(author_id, user)
    return Response(status_code=204)
