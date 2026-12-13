"""Authentication includes expiry, refresh replay and password revocation."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from sqlalchemy import select

from app.core.security import hash_token
from app.models import RefreshSession, User, utcnow
from tests.conftest import PASSWORD, PREFIX


async def test_register_login_refresh_password(
    client: AsyncClient, app: FastAPI
) -> None:
    data = {
        "username": "Reader",
        "password": PASSWORD,
        "first_name": "Anna",
        "last_name": "Reader",
    }
    registered = await client.post(f"{PREFIX}/auth/register", json=data)
    assert registered.status_code == 201
    assert registered.json()["username"] == "reader"
    assert "password" not in registered.text
    duplicate = await client.post(f"{PREFIX}/auth/register", json=data)
    assert duplicate.status_code == 409
    async with app.state.sessions() as session:
        user = await session.scalar(select(User))
        assert user.password_hash.startswith("$argon2")
        assert user.password_hash != PASSWORD
    credentials = {"username": "READER", "password": PASSWORD}
    login = await client.post(f"{PREFIX}/auth/login", json=credentials)
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    me = await client.get(f"{PREFIX}/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["id"] == registered.json()["id"]
    async with app.state.sessions() as session:
        refresh = await session.scalar(select(RefreshSession))
        assert refresh.token_hash == hash_token(tokens["refresh_token"])
        assert refresh.token_hash != tokens["refresh_token"]
    refreshed = await client.post(
        f"{PREFIX}/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != tokens["refresh_token"]
    assert (
        await client.post(
            f"{PREFIX}/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
    ).status_code == 401
    assert (
        await client.post(
            f"{PREFIX}/auth/password",
            headers=headers,
            json={
                "old_password": "wrong-password",
                "new_password": "new-long-password",
            },
        )
    ).status_code == 400
    assert (
        await client.post(
            f"{PREFIX}/auth/password",
            headers=headers,
            json={"old_password": PASSWORD, "new_password": PASSWORD},
        )
    ).status_code == 422
    changed = await client.post(
        f"{PREFIX}/auth/password",
        headers=headers,
        json={"old_password": PASSWORD, "new_password": "new-long-password"},
    )
    assert changed.status_code == 204 and changed.content == b""
    assert (
        await client.get(f"{PREFIX}/auth/me", headers=headers)
    ).status_code == 401
    assert (
        await client.post(
            f"{PREFIX}/auth/refresh",
            json={"refresh_token": refreshed.json()["refresh_token"]},
        )
    ).status_code == 401
    assert (
        await client.post(f"{PREFIX}/auth/login", json=credentials)
    ).status_code == 401
    credentials["password"] = "new-long-password"
    assert (
        await client.post(f"{PREFIX}/auth/login", json=credentials)
    ).status_code == 200


@pytest.mark.parametrize(
    "data",
    [
        {"username": "a", "password": PASSWORD},
        {"username": "reader", "password": "short"},
        {"username": "' OR 1=1 --", "password": PASSWORD},
        {"username": "reader", "password": PASSWORD, "is_admin": True},
    ],
)
async def test_registration_validation(
    client: AsyncClient, data: dict[str, Any]
) -> None:
    response = await client.post(
        f"{PREFIX}/auth/register",
        json={
            "first_name": "Test",
            "last_name": "Reader",
            **data,
        },
    )
    assert response.status_code == 422
    assert PASSWORD not in response.text
    assert all("input" not in error for error in response.json()["detail"])


async def test_unknown_user_and_auth_required(client: AsyncClient) -> None:
    response = await client.post(
        f"{PREFIX}/auth/login",
        json={
            "username": "missing",
            "password": PASSWORD,
        },
    )
    assert response.status_code == 401
    for path in ["auth/me", "favorites", "recommendations"]:
        assert (await client.get(f"{PREFIX}/{path}")).status_code == 401
    assert (
        await client.get(
            f"{PREFIX}/auth/me", headers={"Authorization": "Bearer garbage"}
        )
    ).status_code == 401


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": 1},
        {"sub": "not-an-integer"},
        {"sub": "999999"},
        {"type": "refresh"},
        {"ver": 100},
        {"aud": "another-app"},
    ],
)
async def test_invalid_claims(
    client: AsyncClient,
    auth: dict[str, str],
    app: FastAPI,
    changes: dict[str, Any],
) -> None:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "1",
        "ver": 0,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "type": "access",
        "iss": "library-api",
        "aud": "library-api",
        **changes,
    }
    token = jwt.encode(
        payload,
        app.state.settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    assert (
        await client.get(
            f"{PREFIX}/auth/me", headers={"Authorization": "Bearer " + token}
        )
    ).status_code == 401


async def test_expired_refresh(
    client: AsyncClient, auth: dict[str, str], app: FastAPI
) -> None:
    token = "expired-refresh-token-for-testing"
    async with app.state.sessions() as session:
        session.add(
            RefreshSession(
                token_hash=hash_token(token),
                user_id=1,
                expires_at=utcnow() - timedelta(days=1),
            )
        )
        await session.commit()
    assert (
        await client.post(
            f"{PREFIX}/auth/refresh", json={"refresh_token": token}
        )
    ).status_code == 401


async def test_rate_limit(client: AsyncClient, app: FastAPI) -> None:
    app.state.limiter.limit = 1
    data = {"username": "missing", "password": PASSWORD}
    assert (
        await client.post(f"{PREFIX}/auth/login", json=data)
    ).status_code == 401
    response = await client.post(f"{PREFIX}/auth/login", json=data)
    assert response.status_code == 429
    assert response.headers["retry-after"] == "60"
