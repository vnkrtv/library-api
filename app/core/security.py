"""Argon2 password hashing and short-lived signed access tokens."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings
from app.models.users import User

password_hasher = PasswordHash.recommended()
# Equal-cost verification for unknown usernames reduces timing differences.
DUMMY_HASH = password_hasher.hash("unused-dummy-password")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def access_token(user: User, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.token_version,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_minutes),
            "type": "access",
            "iss": "library-api",
            "aud": "library-api",
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )


def decode_access(token: str, settings: Settings) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        audience="library-api",
        issuer="library-api",
        options={"require": ["sub", "ver", "iat", "exp", "type"]},
    )
