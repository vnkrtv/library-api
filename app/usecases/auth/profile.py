"""Return only public profile fields of the authenticated reader."""

from app.models.users import User
from app.schemas.auth import UserOut


class GetProfileUsecase:
    async def __call__(self, user: User) -> UserOut:
        return UserOut.model_validate(user)
