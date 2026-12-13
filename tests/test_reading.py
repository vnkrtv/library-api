"""Reading list, reviews, derived ratings and recommendation behavior."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.conftest import PREFIX


async def test_private_favorites(
    client: AsyncClient,
    auth: dict[str, str],
    other: dict[str, str],
    catalog: dict[str, Any],
) -> None:
    bid = catalog["book"]["id"]
    created = await client.post(
        f"{PREFIX}/favorites", headers=auth, json={"book_id": bid}
    )
    assert created.status_code == 201
    fid = created.json()["id"]
    url = f"{PREFIX}/favorites/{fid}"
    assert created.json()["status"] == "planned"
    assert (await client.get(url, headers=auth)).status_code == 200
    assert (await client.get(url, headers=other)).status_code == 404
    assert (
        await client.patch(url, headers=other, json={"status": "read"})
    ).status_code == 404
    assert (await client.delete(url, headers=other)).status_code == 404
    assert (await client.get(f"{PREFIX}/favorites", headers=other)).json()[
        "total"
    ] == 0
    assert (
        await client.post(
            f"{PREFIX}/favorites", headers=auth, json={"book_id": bid}
        )
    ).status_code == 409
    for status in ["reading", "read", "planned"]:
        assert (
            await client.patch(url, headers=auth, json={"status": status})
        ).json()["status"] == status
        listing = await client.get(
            f"{PREFIX}/favorites",
            headers=auth,
            params={"status": status, "limit": 1},
        )
        assert listing.json()["total"] == 1
    assert (
        await client.get(
            f"{PREFIX}/favorites", headers=auth, params={"status": "read"}
        )
    ).json()["total"] == 0
    assert (
        await client.patch(url, headers=auth, json={"status": "invalid"})
    ).status_code == 422
    assert (
        await client.post(
            f"{PREFIX}/favorites", headers=auth, json={"book_id": 9999}
        )
    ).status_code == 404
    assert (await client.delete(url, headers=auth)).status_code == 204
    assert (await client.get(url, headers=auth)).status_code == 404


async def test_reviews_ratings_and_cascade(
    client: AsyncClient,
    auth: dict[str, str],
    other: dict[str, str],
    catalog: dict[str, Any],
) -> None:
    bid = catalog["book"]["id"]
    url = f"{PREFIX}/books/{bid}/reviews"
    result = await client.post(
        url, headers=auth, json={"rating": 5, "text": "Хорошая книга"}
    )
    assert result.status_code == 201
    rid = result.json()["id"]
    review_url = f"{PREFIX}/reviews/{rid}"
    assert (await client.get(review_url)).status_code == 200
    assert (
        await client.post(
            url, headers=auth, json={"rating": 4, "text": "Duplicate"}
        )
    ).status_code == 409
    assert (
        await client.post(
            url, headers=other, json={"rating": 3, "text": "Нормально"}
        )
    ).status_code == 201
    book = (await client.get(f"{PREFIX}/books/{bid}")).json()
    assert book["rating"] == 4 and book["review_count"] == 2
    assert (await client.get(url, params={"limit": 1})).json()["total"] == 2
    assert (
        await client.patch(review_url, headers=other, json={"rating": 1})
    ).status_code == 403
    assert (await client.delete(review_url, headers=other)).status_code == 403
    assert (
        await client.patch(
            review_url, headers=auth, json={"rating": 1, "text": "Передумал"}
        )
    ).status_code == 200
    assert (await client.get(f"{PREFIX}/books/{bid}")).json()["rating"] == 2
    assert (await client.delete(review_url, headers=auth)).status_code == 204
    assert (await client.get(review_url)).status_code == 404
    favorite = await client.post(
        f"{PREFIX}/favorites", headers=auth, json={"book_id": bid}
    )
    assert favorite.status_code == 201
    assert (
        await client.delete(f"{PREFIX}/books/{bid}", headers=auth)
    ).status_code == 204
    assert (await client.get(f"{PREFIX}/favorites", headers=auth)).json()[
        "total"
    ] == 0
    assert (await client.get(url)).status_code == 404
    assert (await client.get(f"{PREFIX}/reviews/2")).status_code == 404


@pytest.mark.parametrize(
    "data",
    [
        {"rating": 0, "text": "Valid"},
        {"rating": 6, "text": "Valid"},
        {"rating": 3.5, "text": "Valid"},
        {"rating": True, "text": "Valid"},
        {"rating": 5, "text": " "},
        {"rating": 5, "text": "x" * 5001},
    ],
)
async def test_invalid_review(
    client: AsyncClient, auth: dict[str, str], data: dict[str, Any]
) -> None:
    assert (
        await client.post(f"{PREFIX}/books/1/reviews", headers=auth, json=data)
    ).status_code == 422


async def test_missing_resources(
    client: AsyncClient, auth: dict[str, str]
) -> None:
    for path in ["books/999/reviews", "books/999/content", "reviews/999"]:
        assert (await client.get(f"{PREFIX}/{path}")).status_code == 404
    assert (
        await client.post(
            f"{PREFIX}/books/999/reviews",
            headers=auth,
            json={"rating": 5, "text": "Valid"},
        )
    ).status_code == 404
    assert (
        await client.patch(
            f"{PREFIX}/reviews/999", headers=auth, json={"rating": 1}
        )
    ).status_code == 404
    assert (
        await client.delete(f"{PREFIX}/reviews/999", headers=auth)
    ).status_code == 404


async def test_recommendations(
    client: AsyncClient,
    auth: dict[str, str],
    other: dict[str, str],
    catalog: dict[str, Any],
) -> None:
    source_id = catalog["book"]["id"]
    similar = (
        await client.post(
            f"{PREFIX}/books",
            headers=auth,
            json={
                **catalog["payload"],
                "title": "Похожая книга",
            },
        )
    ).json()
    new_author = (
        await client.post(
            f"{PREFIX}/authors", headers=auth, json={"name": "Другой"}
        )
    ).json()
    new_category = (
        await client.post(
            f"{PREFIX}/categories", headers=auth, json={"name": "Другая"}
        )
    ).json()
    unrelated = (
        await client.post(
            f"{PREFIX}/books",
            headers=auth,
            json={
                **catalog["payload"],
                "title": "Другая книга",
                "author_ids": [new_author["id"]],
                "category_ids": [new_category["id"]],
            },
        )
    ).json()
    # Cold start falls back to actual ratings, then stable IDs.
    await client.post(
        f"{PREFIX}/books/{unrelated['id']}/reviews",
        headers=auth,
        json={"rating": 5, "text": "Отлично"},
    )
    cold = await client.get(f"{PREFIX}/recommendations", headers=auth)
    assert cold.status_code == 200
    assert cold.json()[0]["book"]["id"] == unrelated["id"]
    assert cold.json()[0]["score"] == 0
    await client.post(
        f"{PREFIX}/favorites",
        headers=auth,
        json={"book_id": source_id, "status": "read"},
    )
    warm = (await client.get(f"{PREFIX}/recommendations", headers=auth)).json()
    assert warm[0]["book"]["id"] == similar["id"]
    assert warm[0]["score"] == 3
    assert source_id not in [item["book"]["id"] for item in warm]
    assert (
        await client.get(f"{PREFIX}/recommendations", headers=other)
    ).json()[0]["score"] == 0
    for bid in [similar["id"], unrelated["id"]]:
        await client.post(
            f"{PREFIX}/favorites", headers=auth, json={"book_id": bid}
        )
    assert (
        await client.get(f"{PREFIX}/recommendations", headers=auth)
    ).json() == []
