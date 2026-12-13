"""Public catalog reads; authenticated authors own their catalog changes."""

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, Limit, Offset, Session
from app.models.entities import Author, Category
from app.schemas.dto import (
    AuthorCreate,
    AuthorOut,
    AuthorPatch,
    CategoryCreate,
    CategoryOut,
    Page,
)
from app.services.common import commit, get_or_404, paginate, require_owner

router = APIRouter(tags=["Authors and categories"])


@router.get("/authors", response_model=Page[AuthorOut])
async def list_authors(
    session: Session, limit: Limit = 20, offset: Offset = 0
):
    return await paginate(
        session, select(Author).order_by(Author.id), limit, offset
    )


@router.post("/authors", response_model=AuthorOut, status_code=201)
async def create_author(
    data: AuthorCreate, user: CurrentUser, session: Session
):
    author = Author(**data.model_dump(), owner_id=user.id)
    session.add(author)
    await commit(session)
    return author


@router.get("/authors/{author_id}", response_model=AuthorOut)
async def get_author(author_id: int, session: Session):
    return await get_or_404(session, Author, author_id)


@router.patch("/authors/{author_id}", response_model=AuthorOut)
async def update_author(
    author_id: int,
    data: AuthorPatch,
    user: CurrentUser,
    session: Session,
):
    author = await get_or_404(session, Author, author_id)
    require_owner(author, user)
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(author, key, value)
    await commit(session)
    return author


@router.delete("/authors/{author_id}", status_code=204)
async def delete_author(author_id: int, user: CurrentUser, session: Session):
    author = await get_or_404(session, Author, author_id)
    require_owner(author, user)
    await session.delete(author)
    await commit(session)
    return Response(status_code=204)


@router.get("/categories", response_model=Page[CategoryOut])
async def list_categories(
    session: Session,
    limit: Limit = 20,
    offset: Offset = 0,
):
    return await paginate(
        session, select(Category).order_by(Category.id), limit, offset
    )


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(
    data: CategoryCreate,
    user: CurrentUser,
    session: Session,
):
    category = Category(**data.model_dump(), owner_id=user.id)
    session.add(category)
    await commit(session)
    return category


@router.get("/categories/{category_id}", response_model=CategoryOut)
async def get_category(category_id: int, session: Session):
    return await get_or_404(session, Category, category_id)


@router.patch("/categories/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    data: CategoryCreate,
    user: CurrentUser,
    session: Session,
):
    category = await get_or_404(session, Category, category_id)
    require_owner(category, user)
    category.name = data.name
    await commit(session)
    return category


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(
    category_id: int, user: CurrentUser, session: Session
):
    category = await get_or_404(session, Category, category_id)
    require_owner(category, user)
    await session.delete(category)
    await commit(session)
    return Response(status_code=204)
