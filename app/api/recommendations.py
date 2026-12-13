"""Personal recommendations exclude books already on the reading list."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, Limit, Session
from app.schemas.dto import Recommendation
from app.services.recommendations import recommend

router = APIRouter(tags=["Recommendations"])


@router.get("/recommendations", response_model=list[Recommendation])
async def recommendations(
    user: CurrentUser,
    session: Session,
    limit: Limit = 10,
):
    return await recommend(session, user.id, limit)
