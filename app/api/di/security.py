"""HTTP Bearer extraction; token validation belongs to AuthenticateUsecase."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.di.usecase import provide_auth
from app.models.users import User
from app.usecases.auth.authenticate import AuthenticateUsecase

bearer = HTTPBearer(auto_error=False)


async def current_user(
    usecase: Annotated[
        AuthenticateUsecase, Depends(provide_auth(AuthenticateUsecase))
    ],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ],
) -> User:
    return await usecase(credentials.credentials if credentials else None)


CurrentUser = Annotated[User, Depends(current_user)]
