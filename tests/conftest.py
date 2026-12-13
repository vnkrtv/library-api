"""Each test receives a real isolated SQLite database created by Alembic."""

import pytest
from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.main import create_app

PREFIX = "/api/v1"
PASSWORD = "a-long-test-password"


@pytest.fixture
async def app(tmp_path):
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite+aiosqlite:///{tmp_path}/test.db",
        jwt_secret="test-secret-only-not-for-deployment-12345",
        login_limit=100,
    )
    application = create_app(settings)
    async with LifespanManager(application):
        yield application


@pytest.fixture
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as http:
        yield http


async def register_and_login(client, username="reader"):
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
async def auth(client):
    return await register_and_login(client)


@pytest.fixture
async def other(client):
    return await register_and_login(client, "another")


@pytest.fixture
async def catalog(client, auth):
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
