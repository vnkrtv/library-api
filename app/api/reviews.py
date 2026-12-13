"""One review per reader per book, with owner-only edits."""

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.api.deps import CurrentUser, Limit, Offset, Session
from app.models.entities import Book, Review
from app.schemas.dto import Page, ReviewCreate, ReviewOut, ReviewPatch
from app.services.common import commit, get_or_404, paginate, require_owner

router = APIRouter(tags=["Reviews"])


@router.get("/books/{book_id}/reviews", response_model=Page[ReviewOut])
async def list_reviews(
    book_id: int,
    session: Session,
    limit: Limit = 20,
    offset: Offset = 0,
):
    await get_or_404(session, Book, book_id)
    return await paginate(
        session,
        select(Review).where(Review.book_id == book_id).order_by(Review.id),
        limit,
        offset,
    )


@router.post(
    "/books/{book_id}/reviews", response_model=ReviewOut, status_code=201
)
async def add_review(
    book_id: int,
    data: ReviewCreate,
    user: CurrentUser,
    session: Session,
):
    await get_or_404(session, Book, book_id)
    review = Review(**data.model_dump(), book_id=book_id, user_id=user.id)
    session.add(review)
    await commit(session)
    return review


@router.get("/reviews/{review_id}", response_model=ReviewOut)
async def get_review(review_id: int, session: Session):
    return await get_or_404(session, Review, review_id)


@router.patch("/reviews/{review_id}", response_model=ReviewOut)
async def update_review(
    review_id: int,
    data: ReviewPatch,
    user: CurrentUser,
    session: Session,
):
    review = await get_or_404(session, Review, review_id)
    require_owner(review, user, "user_id")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(review, key, value)
    await commit(session)
    return review


@router.delete("/reviews/{review_id}", status_code=204)
async def delete_review(review_id: int, user: CurrentUser, session: Session):
    review = await get_or_404(session, Review, review_id)
    require_owner(review, user, "user_id")
    await session.delete(review)
    await commit(session)
    return Response(status_code=204)
