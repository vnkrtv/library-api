"""Category persistence."""

from app.crud.base import BaseCRUD
from app.models.categories import Category


class CategoryCRUD(BaseCRUD[Category]):
    model = Category
