"""HTTP adapter for auth; all application rules live in use cases."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.api.di.security import CurrentUser
from app.api.di.usecase import provide, provide_auth
from app.schemas.auth import (
    Credentials,
    PasswordChange,
    RefreshIn,
    Register,
    Tokens,
    UserOut,
)
from app.usecases.auth.change_password import ChangePasswordUsecase
from app.usecases.auth.login import LoginUsecase
from app.usecases.auth.profile import GetProfileUsecase
from app.usecases.auth.refresh import RefreshTokensUsecase
from app.usecases.auth.register import RegisterUsecase

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
async def register(
    data: Register,
    usecase: Annotated[RegisterUsecase, Depends(provide(RegisterUsecase))],
) -> UserOut:
    return await usecase(data)


@router.post("/login", response_model=Tokens)
async def login(
    data: Credentials,
    request: Request,
    usecase: Annotated[LoginUsecase, Depends(provide_auth(LoginUsecase))],
) -> Tokens:
    host = request.client.host if request.client else "local"
    return await usecase(data, host)


@router.post("/refresh", response_model=Tokens)
async def refresh(
    data: RefreshIn,
    request: Request,
    usecase: Annotated[
        RefreshTokensUsecase, Depends(provide_auth(RefreshTokensUsecase))
    ],
) -> Tokens:
    return await usecase(data.refresh_token)


@router.get("/me", response_model=UserOut)
async def me(
    usecase: Annotated[GetProfileUsecase, Depends(GetProfileUsecase)],
    user: CurrentUser,
) -> UserOut:
    return await usecase(user)


@router.post("/password", status_code=204)
async def change_password(
    data: PasswordChange,
    user: CurrentUser,
    usecase: Annotated[
        ChangePasswordUsecase, Depends(provide(ChangePasswordUsecase))
    ],
) -> Response:
    await usecase(data, user)
    return Response(status_code=204)
