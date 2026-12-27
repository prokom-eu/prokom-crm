from typing import Protocol

from core.domain.errors import DomainError


class BreachCheckUnavailableError(DomainError, code="password_check_unavailable"):
    """Nobody could tell whether the password is safe, so it is not accepted."""


class BreachedPasswords(Protocol):
    def contains(self, password: str) -> bool:
        """Whether the password is known from a breach; raises BreachCheckUnavailableError."""
