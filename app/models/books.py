"""Books persistence models."""

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.associations import book_authors, book_categories
from app.models.authors import Author
from app.models.base import Base
from app.models.categories import Category


class Book(Base):
    __tablename__ = "t_book"
    __table_args__ = (CheckConstraint("year BETWEEN 1 AND 9999"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(300), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    year: Mapped[int]
    content: Mapped[str | None] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("t_user.id"))
    authors: Mapped[list[Author]] = relationship(
        secondary=book_authors, lazy="selectin", passive_deletes=True
    )
    categories: Mapped[list[Category]] = relationship(
        secondary=book_categories, lazy="selectin", passive_deletes=True
    )
