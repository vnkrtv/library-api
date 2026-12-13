"""HTTP adapter for reviews; all application rules live in use cases."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit, Offset
from app.schemas.base import Page
from app.schemas.reviews import ReviewCreate, ReviewOut, ReviewPatch
from app.usecases.reviews.create import CreateReviewUsecase
from app.usecases.reviews.delete import DeleteReviewUsecase
from app.usecases.reviews.get import GetReviewUsecase
from app.usecases.reviews.list import ListReviewsUsecase
from app.usecases.reviews.update import UpdateReviewUsecase

router = APIRouter(tags=["Reviews"])


@router.get("/books/{book_id}/reviews", response_model=Page[ReviewOut])
async def list_reviews(
    book_id: int,
    usecase: Annotated[
        ListReviewsUsecase, Depends(provide(ListReviewsUsecase))
    ],
    limit: Limit = 20,
    offset: Offset = 0,
) -> Page[ReviewOut]:
    return await usecase(book_id, limit, offset)


@router.post(
    "/books/{book_id}/reviews", response_model=ReviewOut, status_code=201
)
async def add_review(
    book_id: int,
    data: ReviewCreate,
    user: CurrentUser,
    usecase: Annotated[
        CreateReviewUsecase, Depends(provide(CreateReviewUsecase))
    ],
) -> ReviewOut:
    return await usecase(book_id, data, user)


@router.get("/reviews/{review_id}", response_model=ReviewOut)
async def get_review(
    review_id: int,
    usecase: Annotated[GetReviewUsecase, Depends(provide(GetReviewUsecase))],
) -> ReviewOut:
    return await usecase(review_id)


@router.patch("/reviews/{review_id}", response_model=ReviewOut)
async def update_review(
    review_id: int,
    data: ReviewPatch,
    user: CurrentUser,
    usecase: Annotated[
        UpdateReviewUsecase, Depends(provide(UpdateReviewUsecase))
    ],
) -> ReviewOut:
    return await usecase(review_id, data, user)


@router.delete("/reviews/{review_id}", status_code=204)
async def delete_review(
    review_id: int,
    user: CurrentUser,
    usecase: Annotated[
        DeleteReviewUsecase, Depends(provide(DeleteReviewUsecase))
    ],
) -> Response:
    await usecase(review_id, user)
    return Response(status_code=204)
