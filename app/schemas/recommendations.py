"""Recommendations input and output contracts."""

from app.schemas.base import Schema
from app.schemas.books import BookOut


class Recommendation(Schema):
    book: BookOut
    score: int
    reason: str
