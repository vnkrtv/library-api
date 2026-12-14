"""Initial normalized library schema, frozen independently of ORM models."""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "t_user",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(50), nullable=False, unique=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("token_version", sa.Integer, nullable=False),
    )
    op.create_table(
        "t_refresh_session",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("t_user.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "t_author",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("birth_year", sa.Integer),
        sa.Column("biography", sa.Text, nullable=False),
        sa.Column(
            "owner_id", sa.Integer, sa.ForeignKey("t_user.id"), nullable=False
        ),
    )
    op.create_table(
        "t_category",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column(
            "owner_id", sa.Integer, sa.ForeignKey("t_user.id"), nullable=False
        ),
    )
    op.create_table(
        "t_book",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("content", sa.Text),
        sa.Column(
            "owner_id", sa.Integer, sa.ForeignKey("t_user.id"), nullable=False
        ),
        sa.CheckConstraint("year BETWEEN 1 AND 9999"),
    )
    op.create_table(
        "t_book_author",
        sa.Column(
            "book_id",
            sa.Integer,
            sa.ForeignKey("t_book.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "author_id",
            sa.Integer,
            sa.ForeignKey("t_author.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
    )
    op.create_table(
        "t_book_category",
        sa.Column(
            "book_id",
            sa.Integer,
            sa.ForeignKey("t_book.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "category_id",
            sa.Integer,
            sa.ForeignKey("t_category.id", ondelete="RESTRICT"),
            primary_key=True,
        ),
    )
    op.create_table(
        "t_favorite",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("t_user.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "book_id",
            sa.Integer,
            sa.ForeignKey("t_book.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "book_id"),
        sa.CheckConstraint("status IN ('planned', 'reading', 'read')"),
    )
    op.create_table(
        "t_review",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "user_id", sa.Integer, sa.ForeignKey("t_user.id"), nullable=False
        ),
        sa.Column(
            "book_id",
            sa.Integer,
            sa.ForeignKey("t_book.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rating", sa.Integer, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "book_id"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5"),
    )
    for table, columns in {
        "t_refresh_session": ["user_id"],
        "t_book": ["title"],
        "t_favorite": ["user_id", "book_id"],
        "t_review": ["user_id", "book_id"],
    }.items():
        for column in columns:
            op.create_index(f"ix_{table}_{column}", table, [column])


def downgrade() -> None:
    for table in (
        "t_review",
        "t_favorite",
        "t_book_category",
        "t_book_author",
        "t_book",
        "t_category",
        "t_author",
        "t_refresh_session",
        "t_user",
    ):
        op.drop_table(table)
