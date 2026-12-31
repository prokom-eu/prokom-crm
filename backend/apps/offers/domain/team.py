"""Who works on an offer (docs/07 §3)."""

from enum import StrEnum


class Part(StrEnum):
    # Answers for the offer. One person at a time.
    LEAD = "LEAD"
    HELP = "HELP"
