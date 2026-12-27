"""Base of every broken business rule. One API handler maps it to Problem Details (docs/03 §6)."""

from typing import ClassVar


class DomainError(Exception):
    """Carries a stable `code` for the API and the data of the case, not a text for the user."""

    code: ClassVar[str] = "domain_error"

    def __init_subclass__(cls, *, code: str) -> None:
        super().__init_subclass__()
        cls.code = code

    def __init__(self, **details: object) -> None:
        super().__init__()
        self.details = details

    def __str__(self) -> str:
        # why: messages reach the logs, so they name the data without showing it.
        return f"{self.code} ({', '.join(self.details)})"
