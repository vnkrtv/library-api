"""Check readiness through the database adapter."""

from app.usecases.base import Usecase


class GetHealthUsecase(Usecase):
    async def __call__(self) -> dict[str, str]:
        await self.uow.health.check()
        return {"status": "ok"}
