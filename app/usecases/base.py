"""Shared use-case dependencies; no HTTP requests or SQL queries here."""

from app.core.config import Settings
from app.core.exceptions import Forbidden
from app.infra.database.uow import UnitOfWork
from app.infra.redis.rate_limit import LoginLimiter
from app.models.base import Base
from app.models.users import User


class Usecase:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow: UnitOfWork = uow


class AuthUsecase(Usecase):
    def __init__(
        self, uow: UnitOfWork, settings: Settings, limiter: LoginLimiter
    ) -> None:
        super().__init__(uow)
        self.settings: Settings = settings
        self.limiter: LoginLimiter = limiter


def require_owner(item: Base, user: User, field: str = "owner_id") -> None:
    if getattr(item, field) != user.id:
        raise Forbidden("Only the owner can modify this resource")
