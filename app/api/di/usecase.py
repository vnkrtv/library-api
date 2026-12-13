"""Composition root: only this layer knows how to construct use cases."""

from collections.abc import Callable
from typing import TypeVar

from app.api.di.request import AppSettings, Limiter, Uow
from app.usecases.base import AuthUsecase, Usecase

T = TypeVar("T", bound=Usecase)
A = TypeVar("A", bound=AuthUsecase)


def provide(usecase_type: type[T]) -> Callable[[Uow], T]:
    """Bind a use-case class to the request's shared UnitOfWork."""

    def factory(uow: Uow) -> T:
        return usecase_type(uow)

    return factory


def provide_auth(
    usecase_type: type[A],
) -> Callable[[Uow, AppSettings, Limiter], A]:
    """Authentication also requires signing settings and a login limiter."""

    def factory(uow: Uow, settings: AppSettings, limiter: Limiter) -> A:
        return usecase_type(uow, settings, limiter)

    return factory
