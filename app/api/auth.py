"""Registration, login, refresh rotation and password changes."""

import asyncio

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import delete, select, update

from app.api.deps import CurrentUser, Session
from app.core.security import DUMMY_HASH, password_hasher
from app.models.entities import RefreshSession, User
from app.schemas.dto import (
    Credentials,
    PasswordChange,
    RefreshIn,
    Register,
    Tokens,
    UserOut,
)
from app.services.auth import issue_tokens, rotate_token
from app.services.common import commit

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserOut, status_code=201)
async def register(data: Register, session: Session):
    user = User(
        **data.model_dump(exclude={"password"}),
        password_hash=await asyncio.to_thread(
            password_hasher.hash, data.password
        ),
    )
    session.add(user)
    await commit(session)
    return user


@router.post("/login", response_model=Tokens)
async def login(data: Credentials, request: Request, session: Session):
    # Do not trust caller-controlled X-Forwarded-For headers.
    host = request.client.host if request.client else "local"
    await request.app.state.limiter.check(host)
    user = await session.scalar(
        select(User).where(User.username == data.username)
    )
    valid = await asyncio.to_thread(
        password_hasher.verify,
        data.password,
        user.password_hash if user else DUMMY_HASH,
    )
    if not valid or user is None:
        raise HTTPException(401, "Incorrect username or password")
    return await issue_tokens(session, user, request.app.state.settings)


@router.post("/refresh", response_model=Tokens)
async def refresh(data: RefreshIn, request: Request, session: Session):
    return await rotate_token(
        session, data.refresh_token, request.app.state.settings
    )


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser):
    return user


@router.post("/password", status_code=204)
async def change_password(
    data: PasswordChange,
    user: CurrentUser,
    session: Session,
):
    valid = await asyncio.to_thread(
        password_hasher.verify, data.old_password, user.password_hash
    )
    if not valid:
        raise HTTPException(400, "Incorrect old password")
    if data.old_password == data.new_password:
        raise HTTPException(422, "New password must differ")
    new_hash = await asyncio.to_thread(password_hasher.hash, data.new_password)
    # Compare-and-swap prevents two simultaneous changes using the old secret.
    result = await session.execute(
        update(User)
        .where(User.id == user.id, User.password_hash == user.password_hash)
        .values(password_hash=new_hash, token_version=User.token_version + 1)
    )
    if result.rowcount != 1:
        raise HTTPException(
            409, "Password changed concurrently; sign in again"
        )
    await session.execute(
        delete(RefreshSession).where(RefreshSession.user_id == user.id)
    )
    await commit(session)
    return Response(status_code=204)
