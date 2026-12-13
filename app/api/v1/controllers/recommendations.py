"""HTTP adapter for personal recommendations."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide
from app.api.utils.pagination import Limit
from app.schemas.recommendations import Recommendation
from app.usecases.recommendations.get import GetRecommendationsUsecase

router = APIRouter(tags=["Recommendations"])


@router.get("/recommendations", response_model=list[Recommendation])
async def recommendations(
    user: CurrentUser,
    usecase: Annotated[
        GetRecommendationsUsecase, Depends(provide(GetRecommendationsUsecase))
    ],
    limit: Limit = 10,
) -> list[Recommendation]:
    return await usecase(user, limit)
