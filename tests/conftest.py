"""Each test uses an isolated PostgreSQL database initialized by Alembic."""

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from typing import Any
from uuid import uuid4

import asyncpg
import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url

from app.core.config import Settings
from app.main import create_app

PREFIX = "/api/v1"
PASSWORD = "a-long-test-password"


@pytest.fixture
def database_url() -> Iterator[str]:
    """Create only a uniquely named test DB; never reset an existing DB."""
    admin_url = make_url(
        os.getenv(
            "TEST_DATABASE_URL",
            "postgresql+asyncpg://library:library@127.0.0.1:15432/postgres",
        )
    )
    name = "library_test_" + uuid4().hex
    dsn = admin_url.set(drivername="postgresql").render_as_string(
        hide_password=False
    )

    async def execute(statement: str) -> None:
        connection = await asyncpg.connect(dsn)
        try:
            await connection.execute(statement)
        finally:
            await connection.close()

    # The identifier is generated locally from a UUID, never from input.
    asyncio.run(execute(f'CREATE DATABASE "{name}"'))
    try:
        yield admin_url.set(
            drivername="postgresql+asyncpg", database=name
        ).render_as_string(hide_password=False)
    finally:
        asyncio.run(execute(f'DROP DATABASE "{name}" WITH (FORCE)'))


@pytest.fixture
async def app(database_url: str) -> AsyncIterator[FastAPI]:
    settings = Settings(
        _env_file=None,
        database_url=database_url,
        jwt_secret="test-secret-only-not-for-deployment-12345",
        login_limit=100,
    )
    application = create_app(settings)
    async with LifespanManager(application):
        yield application


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as http:
        yield http


async def register_and_login(
    client: AsyncClient, username: str = "reader"
) -> dict[str, str]:
    data = {
        "username": username,
        "password": PASSWORD,
        "first_name": "Test",
        "last_name": "Reader",
    }
    response = await client.post(f"{PREFIX}/auth/register", json=data)
    assert response.status_code == 201, response.text
    response = await client.post(
        f"{PREFIX}/auth/login",
        json={
            "username": username,
            "password": PASSWORD,
        },
    )
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


@pytest.fixture
async def auth(client: AsyncClient) -> dict[str, str]:
    return await register_and_login(client)


@pytest.fixture
async def other(client: AsyncClient) -> dict[str, str]:
    return await register_and_login(client, "another")


@pytest.fixture
async def catalog(client: AsyncClient, auth: dict[str, str]) -> dict[str, Any]:
    author = await client.post(
        f"{PREFIX}/authors",
        headers=auth,
        json={"name": "Тестовый Автор", "birth_year": 1900},
    )
    category = await client.post(
        f"{PREFIX}/categories", headers=auth, json={"name": "Фантастика"}
    )
    assert author.status_code == category.status_code == 201
    payload = {
        "title": "Учебная книга",
        "year": 2020,
        "description": "Описание",
        "content": "Учебный текст.",
        "author_ids": [author.json()["id"]],
        "category_ids": [category.json()["id"]],
    }
    book = await client.post(f"{PREFIX}/books", headers=auth, json=payload)
    assert book.status_code == 201, book.text
    return {
        "author": author.json(),
        "category": category.json(),
        "book": book.json(),
        "payload": payload,
    }
