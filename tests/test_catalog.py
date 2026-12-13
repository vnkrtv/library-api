"""Catalog CRUD, reference integrity, filters, ownership and input limits."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.conftest import PREFIX


async def test_catalog_crud(
    client: AsyncClient, auth: dict[str, str], catalog: dict[str, Any]
) -> None:
    aid = catalog["author"]["id"]
    cid = catalog["category"]["id"]
    bid = catalog["book"]["id"]
    for resource, item_id in [
        ("authors", aid),
        ("categories", cid),
        ("books", bid),
    ]:
        listing = await client.get(f"{PREFIX}/{resource}")
        assert listing.status_code == 200
        assert listing.json()["total"] == 1
        item = await client.get(f"{PREFIX}/{resource}/{item_id}")
        assert item.status_code == 200 and item.json()["id"] == item_id
    updated = await client.patch(
        f"{PREFIX}/authors/{aid}",
        headers=auth,
        json={"name": "Другой автор", "birth_year": None},
    )
    assert updated.status_code == 200
    assert updated.json()["birth_year"] is None
    updated = await client.patch(
        f"{PREFIX}/categories/{cid}", headers=auth, json={"name": "История"}
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "история"
    read = await client.get(f"{PREFIX}/books/{bid}/content")
    assert read.status_code == 200
    assert read.json()["content"] == "Учебный текст."
    updated = await client.patch(
        f"{PREFIX}/books/{bid}",
        headers=auth,
        json={
            "title": "Обновлено",
            "year": 2021,
            "content": None,
            "author_ids": [aid],
            "category_ids": [cid],
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["title"] == "Обновлено"
    assert (
        await client.get(f"{PREFIX}/books/{bid}/content")
    ).status_code == 404
    # Referenced metadata must not silently disappear from existing books.
    for resource, item_id in [("authors", aid), ("categories", cid)]:
        assert (
            await client.delete(f"{PREFIX}/{resource}/{item_id}", headers=auth)
        ).status_code == 409
    for resource, item_id in [
        ("books", bid),
        ("authors", aid),
        ("categories", cid),
    ]:
        deleted = await client.delete(
            f"{PREFIX}/{resource}/{item_id}", headers=auth
        )
        assert deleted.status_code == 204 and deleted.content == b""
        assert (
            await client.get(f"{PREFIX}/{resource}/{item_id}")
        ).status_code == 404


async def test_metadata_duplicate_and_relations(
    client: AsyncClient, auth: dict[str, str], catalog: dict[str, Any]
) -> None:
    response = await client.post(
        f"{PREFIX}/categories", headers=auth, json={"name": " ФАНТАСТИКА "}
    )
    assert response.status_code == 409
    for field in ["author_ids", "category_ids"]:
        payload = {**catalog["payload"], field: [99999]}
        response = await client.post(
            f"{PREFIX}/books", headers=auth, json=payload
        )
        assert response.status_code == 422
        response = await client.patch(
            f"{PREFIX}/books/{catalog['book']['id']}",
            headers=auth,
            json={field: [99999]},
        )
        assert response.status_code == 422
    assert (await client.get(f"{PREFIX}/books")).json()["total"] == 1


async def test_search_filters_pagination(
    client: AsyncClient, auth: dict[str, str], catalog: dict[str, Any]
) -> None:
    second = await client.post(
        f"{PREFIX}/books",
        headers=auth,
        json={
            **catalog["payload"],
            "title": "100%_literal",
            "year": 1990,
        },
    )
    assert second.status_code == 201
    cases = [
        ({"title": "Учебная"}, 1),
        ({"title": "%_"}, 1),
        ({"title": "' OR 1=1 --"}, 0),
        ({"author": "Тестовый"}, 2),
        ({"author": "nobody"}, 0),
        ({"category_id": catalog["category"]["id"]}, 2),
        ({"category_id": 9999}, 0),
        ({"year_from": 2000}, 1),
        ({"year_to": 1995}, 1),
        ({"year_from": 1990, "year_to": 1990}, 1),
    ]
    for params, total in cases:
        result = await client.get(f"{PREFIX}/books", params=params)
        assert result.status_code == 200
        assert result.json()["total"] == total, params
    for sort, first in [("year", 1990), ("-year", 2020)]:
        result = await client.get(f"{PREFIX}/books", params={"sort": sort})
        assert result.json()["items"][0]["year"] == first
    page = (
        await client.get(
            f"{PREFIX}/books",
            params={
                "limit": 1,
                "offset": 1,
                "sort": "id",
            },
        )
    ).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    assert page["items"][0]["id"] == second.json()["id"]
    assert (await client.get(f"{PREFIX}/books", params={"offset": 20})).json()[
        "items"
    ] == []


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"sort": "DROP TABLE"},
        {"year_from": 2025, "year_to": 1900},
        {"year_to": 0},
        {"category_id": -1},
        {"title": ""},
    ],
)
async def test_invalid_search(
    client: AsyncClient, params: dict[str, Any]
) -> None:
    assert (
        await client.get(f"{PREFIX}/books", params=params)
    ).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"title": " "},
        {"year": 0},
        {"year": 10000},
        {"author_ids": []},
        {"category_ids": []},
        {"author_ids": [1, 1]},
        {"category_ids": [1, 1]},
        {"owner_id": 99},
        {"title": "x" * 301},
        {"author_ids": [-1]},
    ],
)
async def test_invalid_book_create(
    client: AsyncClient, auth: dict[str, str], change: dict[str, Any]
) -> None:
    payload = {
        "title": "Valid",
        "year": 2020,
        "author_ids": [1],
        "category_ids": [1],
        **change,
    }
    assert (
        await client.post(f"{PREFIX}/books", headers=auth, json=payload)
    ).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"title": None},
        {"author_ids": None},
        {"category_ids": None},
        {"author_ids": [1, 1]},
        {"category_ids": [1, 1]},
        {"year": None},
    ],
)
async def test_invalid_book_patch(
    client: AsyncClient, auth: dict[str, str], change: dict[str, Any]
) -> None:
    assert (
        await client.patch(f"{PREFIX}/books/1", headers=auth, json=change)
    ).status_code == 422


async def test_owner_protection(
    client: AsyncClient,
    auth: dict[str, str],
    other: dict[str, str],
    catalog: dict[str, Any],
) -> None:
    for resource, item_id, patch in [
        ("books", catalog["book"]["id"], {"title": "Stolen"}),
        ("authors", catalog["author"]["id"], {"name": "Stolen"}),
        ("categories", catalog["category"]["id"], {"name": "Stolen"}),
    ]:
        url = f"{PREFIX}/{resource}/{item_id}"
        assert (
            await client.patch(url, headers=other, json=patch)
        ).status_code == 403
        assert (await client.delete(url, headers=other)).status_code == 403
        assert (await client.patch(url, json=patch)).status_code == 401
        assert (await client.delete(url)).status_code == 401
        assert (
            await client.patch(
                f"{PREFIX}/{resource}/9999", headers=auth, json=patch
            )
        ).status_code == 404
        assert (
            await client.delete(f"{PREFIX}/{resource}/9999", headers=auth)
        ).status_code == 404


@pytest.mark.parametrize(
    "resource,data",
    [
        ("authors", {"name": " "}),
        ("categories", {"name": " "}),
        ("authors", {"name": "Valid", "birth_year": -1}),
        ("authors", {"name": "Valid", "owner_id": 99}),
    ],
)
async def test_invalid_metadata(
    client: AsyncClient,
    auth: dict[str, str],
    resource: str,
    data: dict[str, Any],
) -> None:
    assert (
        await client.post(f"{PREFIX}/{resource}", headers=auth, json=data)
    ).status_code == 422
