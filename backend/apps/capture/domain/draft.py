"""What somebody has caught in a few seconds, before it becomes a customer, a case or a task."""

from enum import StrEnum


class DraftState(StrEnum):
    OPEN = "OPEN"
    FINISHED = "FINISHED"
    REJECTED = "REJECTED"


class DraftSource(StrEnum):
    """Where it comes from. Each of them is ours: a draft is written by a person of the team."""

    PANEL = "PANEL"


class Missing(StrEnum):
    # What the customer wants.
    NEED = "NEED"
    # How to reach the customer.
    CONTACT = "CONTACT"


def what_is_missing(text: str, *, has_contact: bool) -> tuple[Missing, ...]:
    """A bare number in the text is a contact and not a need."""
    says_something = any(sign.isalpha() for sign in text)
    lacks = {Missing.NEED: not says_something, Missing.CONTACT: not has_contact}
    return tuple(one for one, is_missing in lacks.items() if is_missing)
