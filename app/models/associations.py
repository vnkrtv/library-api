from sqlalchemy import (
    Column,
    ForeignKey,
    Table,
)

from app.models.base import Base

book_authors = Table(
    "book_authors",
    Base.metadata,
    Column(
        "book_id", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "author_id",
        ForeignKey("authors.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)

book_categories = Table(
    "book_categories",
    Base.metadata,
    Column(
        "book_id", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "category_id",
        ForeignKey("categories.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)
