"""Book CRUD, search and optional plain-text reading endpoint."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response

from app.api.deps import CurrentUser, Limit, Offset, Session
from app.models.entities import Book
from app.schemas.dto import BookContent, BookCreate, BookOut, BookPatch, Page
from app.services.books import assign_relations, book_outputs, catalog_query
from app.services.common import commit, get_or_404, paginate, require_owner

router = APIRouter(prefix="/books", tags=["Books"])


@router.get("", response_model=Page[BookOut])
async def list_books(
    session: Session,
    title: Annotated[str | None, Query(min_length=1, max_length=300)] = None,
    author: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    year_from: Annotated[int | None, Query(ge=1, le=9999)] = None,
    year_to: Annotated[int | None, Query(ge=1, le=9999)] = None,
    sort: Literal["title", "year", "-year", "id"] = "title",
    limit: Limit = 20,
    offset: Offset = 0,
):
    if year_from is not None and year_to is not None and year_from > year_to:
        raise HTTPException(422, "year_from must not exceed year_to")
    page = await paginate(
        session,
        catalog_query(title, author, category_id, year_from, year_to, sort),
        limit,
        offset,
    )
    page["items"] = await book_outputs(session, page["items"])
    return page


@router.post("", response_model=BookOut, status_code=201)
async def create_book(data: BookCreate, user: CurrentUser, session: Session):
    values = data.model_dump()
    book = Book(owner_id=user.id)
    await assign_relations(session, book, values)
    for key, value in values.items():
        setattr(book, key, value)
    session.add(book)
    await commit(session)
    return (await book_outputs(session, [book]))[0]


@router.get("/{book_id}", response_model=BookOut)
async def get_book(book_id: int, session: Session):
    book = await get_or_404(session, Book, book_id)
    return (await book_outputs(session, [book]))[0]


@router.get("/{book_id}/content", response_model=BookContent)
async def read_book(book_id: int, session: Session):
    book = await get_or_404(session, Book, book_id)
    if not book.content:
        raise HTTPException(404, "This book has no text available")
    return BookContent(book_id=book.id, content=book.content)


@router.patch("/{book_id}", response_model=BookOut)
async def update_book(
    book_id: int,
    data: BookPatch,
    user: CurrentUser,
    session: Session,
):
    book = await get_or_404(session, Book, book_id)
    require_owner(book, user)
    values = data.model_dump(exclude_unset=True)
    await assign_relations(session, book, values)
    for key, value in values.items():
        setattr(book, key, value)
    await commit(session)
    return (await book_outputs(session, [book]))[0]


@router.delete("/{book_id}", status_code=204)
async def delete_book(book_id: int, user: CurrentUser, session: Session):
    book = await get_or_404(session, Book, book_id)
    require_owner(book, user)
    await session.delete(book)
    await commit(session)
    return Response(status_code=204)
