"""Shared use-case dependencies; no HTTP requests or SQL queries here."""

from app.core.config import Settings
from app.core.exceptions import Forbidden
from app.infra.database.uow import UnitOfWork
from app.infra.redis.rate_limit import LoginLimiter


class Usecase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow


class AuthUsecase(Usecase):
    def __init__(
        self, uow: UnitOfWork, settings: Settings, limiter: LoginLimiter
    ):
        super().__init__(uow)
        self.settings = settings
        self.limiter = limiter


def require_owner(item, user, field="owner_id") -> None:
    if getattr(item, field) != user.id:
        raise Forbidden("Only the owner can modify this resource")
