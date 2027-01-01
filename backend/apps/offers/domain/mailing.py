from enum import StrEnum


class WhyNotMailed(StrEnum):
    """Why the system has stopped trying to send a mail with an offer."""

    # The server knows no such address.
    ADDRESS = "ADDRESS"
    # The server does not want this mail, e.g. because it is too big.
    REJECTED = "REJECTED"
    # The server went silent with the mail in hand. The customer may have got it.
    UNKNOWN = "UNKNOWN"
    # Refused, outdated or replaced by a newer version before the mail went out.
    CHANGED = "CHANGED"
    # The offers are turned off, or whoever asked may not send them any more.
    STOPPED = "STOPPED"
    # The offer could not be printed.
    NO_FILE = "NO_FILE"
    # The mailbox, or the whole system, did not work for too long.
    LATE = "LATE"
