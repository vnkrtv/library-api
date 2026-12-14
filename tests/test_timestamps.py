"""Timezone-aware persistence and UTC defaults for API and SQL inserts."""

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select, text

from app.models import Favorite, RefreshSession, Review, utcnow
from tests.conftest import PREFIX


def assert_utc(value: datetime) -> None:
    assert value.tzinfo is not None
    assert value.utcoffset() == timedelta(0)


async def test_timestamps_are_aware_and_default_to_utc(
    client: AsyncClient,
    app: FastAPI,
    auth: dict[str, str],
    catalog: dict[str, Any],
) -> None:
    assert_utc(utcnow())
    book_id = catalog["book"]["id"]
    favorite = await client.post(
        f"{PREFIX}/favorites", headers=auth, json={"book_id": book_id}
    )
    review = await client.post(
        f"{PREFIX}/books/{book_id}/reviews",
        headers=auth,
        json={"rating": 5, "text": "UTC test"},
    )
    assert favorite.status_code == review.status_code == 201
    for response, field in ((favorite, "added_at"), (review, "created_at")):
        value = datetime.fromisoformat(
            response.json()[field].replace("Z", "+00:00")
        )
        assert_utc(value)

    async with app.state.sessions() as session:
        assert await session.scalar(text("SHOW timezone")) == "UTC"
        stored_favorite = await session.get(Favorite, favorite.json()["id"])
        stored_review = await session.get(Review, review.json()["id"])
        stored_refresh = await session.scalar(select(RefreshSession))
        assert stored_favorite is not None
        assert stored_review is not None
        assert stored_refresh is not None
        for value in (
            stored_favorite.added_at,
            stored_review.created_at,
            stored_refresh.expires_at,
        ):
            assert_utc(value)

        # SQL inserts omit dates, bypassing Python defaults entirely.
        parameters = {"user": stored_review.user_id, "book": book_id}
        await session.delete(stored_favorite)
        await session.delete(stored_review)
        await session.flush()
        for statement in (
            "INSERT INTO t_favorite (user_id, book_id, status) "
            "VALUES (:user, :book, 'planned') RETURNING added_at",
            "INSERT INTO t_review (user_id, book_id, rating, text) "
            "VALUES (:user, :book, 5, 'SQL default') RETURNING created_at",
        ):
            value = await session.scalar(text(statement), parameters)
            assert_utc(value)

        # A non-UTC input denotes the same instant after storage and reload.
        expiry = datetime(2030, 1, 1, 12, tzinfo=timezone(timedelta(hours=3)))
        stored_refresh.expires_at = expiry
        await session.flush()
        await session.refresh(stored_refresh)
        assert_utc(stored_refresh.expires_at)
        assert stored_refresh.expires_at == expiry
        assert stored_refresh.expires_at.hour == 9
