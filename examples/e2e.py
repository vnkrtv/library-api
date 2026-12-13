"""A complete reader journey over real HTTP (never ASGITransport)."""

import argparse
import asyncio
import uuid
from typing import Any

import httpx


async def journey(base_url: str) -> None:
    suffix = uuid.uuid4().hex[:12]
    prefix = "/api/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=15) as client:

        async def request(
            method: str, path: str, status: int = 200, **kwargs: Any
        ) -> Any:
            response = await client.request(method, prefix + path, **kwargs)
            assert response.status_code == status, (
                f"{method} {path}: expected {status}, "
                f"got {response.status_code}"
            )
            return response.json() if response.content else None

        credentials = {
            "username": "e2e_" + suffix,
            "password": "e2e-password-" + uuid.uuid4().hex,
        }
        await request(
            "POST",
            "/auth/register",
            201,
            json={
                **credentials,
                "first_name": "E2E",
                "last_name": "Reader",
            },
        )
        tokens = await request("POST", "/auth/login", json=credentials)
        client.headers["Authorization"] = "Bearer " + tokens["access_token"]
        author = await request(
            "POST", "/authors", 201, json={"name": "E2E Author " + suffix}
        )
        category = await request(
            "POST", "/categories", 201, json={"name": "e2e " + suffix}
        )
        book = await request(
            "POST",
            "/books",
            201,
            json={
                "title": "E2E Book " + suffix,
                "year": 2026,
                "author_ids": [author["id"]],
                "category_ids": [category["id"]],
                "content": "Original short example for the automated test.",
            },
        )
        found = await request("GET", "/books", params={"title": suffix})
        assert found["total"] == 1 and found["items"][0]["id"] == book["id"]
        content = await request("GET", f"/books/{book['id']}/content")
        assert content["content"].startswith("Original")
        favorite = await request(
            "POST", "/favorites", 201, json={"book_id": book["id"]}
        )
        for status in ("reading", "read"):
            result = await request(
                "PATCH",
                f"/favorites/{favorite['id']}",
                json={"status": status},
            )
            assert result["status"] == status
        await request(
            "POST",
            f"/books/{book['id']}/reviews",
            201,
            json={"rating": 5, "text": "E2E review"},
        )
        rated = await request("GET", f"/books/{book['id']}")
        assert rated["rating"] == 5 and rated["review_count"] == 1
        recommendations = await request("GET", "/recommendations")
        assert book["id"] not in [
            item["book"]["id"] for item in recommendations
        ]
        rotated = await request(
            "POST",
            "/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        client.headers["Authorization"] = "Bearer " + rotated["access_token"]
        await request("GET", "/auth/me")
        await request("DELETE", f"/favorites/{favorite['id']}", 204)
        await request("DELETE", f"/books/{book['id']}", 204)
        await request("DELETE", f"/authors/{author['id']}", 204)
        await request("DELETE", f"/categories/{category['id']}", 204)
        await request("GET", f"/books/{book['id']}", 404)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:18000")
    args = parser.parse_args()
    asyncio.run(journey(args.base_url))
    print("E2E passed")
