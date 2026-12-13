"""Application failures; the HTTP adapter assigns transport status codes."""


class ApplicationError(Exception):
    """An expected failure with a public, secret-free message."""


class NotFound(ApplicationError):
    pass


class Forbidden(ApplicationError):
    pass


class Conflict(ApplicationError):
    pass


class InvalidInput(ApplicationError):
    pass


class BadRequest(ApplicationError):
    pass


class AuthenticationError(ApplicationError):
    pass


class InvalidAccessToken(AuthenticationError):
    pass


class Unavailable(ApplicationError):
    pass


class RateLimited(ApplicationError):
    def __init__(self, message: str, retry_after: int) -> None:
        super().__init__(message)
        self.retry_after: int = retry_after
