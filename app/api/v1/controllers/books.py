"""HTTP adapter for books; all application rules live in use cases."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit, Offset
from app.schemas.base import Page
from app.schemas.books import BookContent, BookCreate, BookOut, BookPatch
from app.usecases.books.create import CreateBookUsecase
from app.usecases.books.delete import DeleteBookUsecase
from app.usecases.books.get import GetBookUsecase
from app.usecases.books.list import ListBooksUsecase
from app.usecases.books.read import ReadBookUsecase
from app.usecases.books.update import UpdateBookUsecase

router = APIRouter(prefix="/books", tags=["Books"])


@router.get("", response_model=Page[BookOut])
async def list_books(
    usecase: Annotated[ListBooksUsecase, Depends(provide(ListBooksUsecase))],
    title: Annotated[str | None, Query(min_length=1, max_length=300)] = None,
    author: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    year_from: Annotated[int | None, Query(ge=1, le=9999)] = None,
    year_to: Annotated[int | None, Query(ge=1, le=9999)] = None,
    sort: Literal["title", "year", "-year", "id"] = "title",
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[BookOut]:
    return await usecase(
        title=title,
        author=author,
        category_id=category_id,
        year_from=year_from,
        year_to=year_to,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=BookOut, status_code=201)
async def create_book(
    data: BookCreate,
    user: CurrentUser,
    usecase: Annotated[CreateBookUsecase, Depends(provide(CreateBookUsecase))],
) -> BookOut:
    return await usecase(data, user)


@router.get("/{book_id}", response_model=BookOut)
async def get_book(
    book_id: int,
    usecase: Annotated[GetBookUsecase, Depends(provide(GetBookUsecase))],
) -> BookOut:
    return await usecase(book_id)


@router.get("/{book_id}/content", response_model=BookContent)
async def read_book(
    book_id: int,
    usecase: Annotated[ReadBookUsecase, Depends(provide(ReadBookUsecase))],
) -> BookContent:
    return await usecase(book_id)


@router.patch("/{book_id}", response_model=BookOut)
async def update_book(
    book_id: int,
    data: BookPatch,
    user: CurrentUser,
    usecase: Annotated[UpdateBookUsecase, Depends(provide(UpdateBookUsecase))],
) -> BookOut:
    return await usecase(book_id, data, user)


@router.delete("/{book_id}", status_code=204)
async def delete_book(
    book_id: int,
    user: CurrentUser,
    usecase: Annotated[DeleteBookUsecase, Depends(provide(DeleteBookUsecase))],
) -> Response:
    await usecase(book_id, user)
    return Response(status_code=204)
