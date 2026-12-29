from enum import StrEnum


class Origin(StrEnum):
    """Who wanted it done."""

    PERSON = "PERSON"
    AGENT = "AGENT"
    RULE = "RULE"


class CommentSource(StrEnum):
    """Where the text comes from. Mail and the portal come later, and they will not be ours."""

    PANEL = "PANEL"
