"""Public operational endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.di.usecase import provide
from app.usecases.health import GetHealthUsecase

router = APIRouter(tags=["Operations"])


@router.get("/health")
async def health(
    usecase: Annotated[GetHealthUsecase, Depends(provide(GetHealthUsecase))],
) -> dict[str, str]:
    return await usecase()
