"""How a person looks at the cases."""

from enum import StrEnum


class CaseLayout(StrEnum):
    BOARD = "board"
    LIST = "list"


class CaseWhose(StrEnum):
    ALL = "ALL"
    MINE = "MINE"
    # New ones that nobody has taken.
    FREE = "FREE"
