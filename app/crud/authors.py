"""Author persistence."""

from app.crud.base import BaseCRUD
from app.models.authors import Author


class AuthorCRUD(BaseCRUD[Author]):
    model = Author
