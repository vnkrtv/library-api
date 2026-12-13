from sqlalchemy import (
    Column,
    ForeignKey,
    Table,
)

from app.models.base import Base

book_authors = Table(
    "t_book_author",
    Base.metadata,
    Column(
        "book_id",
        ForeignKey("t_book.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "author_id",
        ForeignKey("t_author.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)

book_categories = Table(
    "t_book_category",
    Base.metadata,
    Column(
        "book_id",
        ForeignKey("t_book.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "category_id",
        ForeignKey("t_category.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
)
