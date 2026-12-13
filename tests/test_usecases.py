"""Application scenarios and transaction guarantees without an HTTP adapter."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import Conflict
from app.crud.refresh_sessions import RefreshSessionCRUD
from app.infra.database.uow import UnitOfWork
from app.models import Book, RefreshSession, User
from app.schemas.auth import Credentials, PasswordChange, Register, UserOut
from app.schemas.authors import AuthorCreate
from app.schemas.books import BookCreate
from app.schemas.categories import CategoryCreate
from app.usecases.auth.change_password import ChangePasswordUsecase
from app.usecases.auth.login import LoginUsecase
from app.usecases.auth.refresh import RefreshTokensUsecase
from app.usecases.auth.register import RegisterUsecase
from app.usecases.authors.create import CreateAuthorUsecase
from app.usecases.books.create import CreateBookUsecase
from app.usecases.categories.create import CreateCategoryUsecase

PASSWORD = "a-long-usecase-test-password"


async def register_reader(uow: UnitOfWork) -> UserOut:
    return await RegisterUsecase(uow)(
        Register(
            username="usecase_reader",
            password=PASSWORD,
            first_name="Usecase",
            last_name="Reader",
        )
    )


async def test_create_book_without_http(app: FastAPI) -> None:
    async with app.state.sessions() as session:
        uow = UnitOfWork(session)
        profile = await register_reader(uow)
        user = await uow.users.get(profile.id)
        author = await CreateAuthorUsecase(uow)(
            AuthorCreate(name="Author"), user
        )
        category = await CreateCategoryUsecase(uow)(
            CategoryCreate(name="Fiction"), user
        )
        book = await CreateBookUsecase(uow)(
            BookCreate(
                title="A book created without FastAPI",
                year=2026,
                author_ids=[author.id],
                category_ids=[category.id],
            ),
            user,
        )
        assert book.authors[0].id == author.id
        assert book.categories[0].id == category.id
    # A new session sees a committed book, not merely a flushed object.
    async with app.state.sessions() as session:
        stored = await session.get(Book, book.id)
        assert stored.title == book.title


async def test_failed_refresh_preserves_old_session(app: FastAPI) -> None:
    async with app.state.sessions() as session:
        uow = UnitOfWork(session)
        await register_reader(uow)
        tokens = await LoginUsecase(
            uow, app.state.settings, app.state.limiter
        )(Credentials(username="usecase_reader", password=PASSWORD), "local")
        refresh = RefreshTokensUsecase(
            uow, app.state.settings, app.state.limiter
        )
        with patch.object(
            RefreshSessionCRUD,
            "create",
            side_effect=RuntimeError("storage failure"),
        ):
            with pytest.raises(RuntimeError, match="storage failure"):
                await refresh(tokens.refresh_token)
        # Consuming the old token was rolled back together with the failure.
        assert (
            await session.scalar(
                select(func.count()).select_from(RefreshSession)
            )
            == 1
        )
        rotated = await refresh(tokens.refresh_token)
        assert rotated.refresh_token != tokens.refresh_token


async def test_password_change_rolls_back_if_revocation_fails(
    app: FastAPI,
) -> None:
    async with app.state.sessions() as session:
        uow = UnitOfWork(session)
        profile = await register_reader(uow)
        user = await uow.users.get(profile.id)
        original_hash = user.password_hash
        with patch.object(
            RefreshSessionCRUD,
            "revoke_user",
            side_effect=RuntimeError("revocation failure"),
        ):
            with pytest.raises(RuntimeError, match="revocation failure"):
                await ChangePasswordUsecase(uow)(
                    PasswordChange(
                        old_password=PASSWORD,
                        new_password="changed-password",
                    ),
                    user,
                )
    async with app.state.sessions() as session:
        stored = await session.get(User, profile.id)
        assert stored.password_hash == original_hash
        assert stored.token_version == 0


@pytest.mark.parametrize(
    "database_error, expected",
    [
        (IntegrityError("commit", {}, Exception("constraint")), Conflict),
        (RuntimeError("commit unavailable"), RuntimeError),
    ],
)
async def test_failed_commit_rolls_back_flushed_data(
    app: FastAPI, database_error: Exception, expected: type[Exception]
) -> None:
    async with app.state.sessions() as session:
        with patch.object(
            session, "commit", new=AsyncMock(side_effect=database_error)
        ):
            with pytest.raises(expected):
                await register_reader(UnitOfWork(session))
    async with app.state.sessions() as session:
        assert (
            await session.scalar(select(func.count()).select_from(User)) == 0
        )
