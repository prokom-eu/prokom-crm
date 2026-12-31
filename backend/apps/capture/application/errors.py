from core.domain.errors import DomainError


class DraftTooLongError(DomainError, code="draft_too_long"):
    pass


class DraftClosedError(DomainError, code="draft_closed"):
    """Somebody has already decided about it."""


class DraftNotFinishedError(DomainError, code="draft_not_finished"):
    """Nothing to open again."""


class DraftChangedError(DomainError, code="draft_changed"):
    """Somebody else has saved it since the person opened it."""


class DraftUnchangedError(DomainError, code="draft_unchanged"):
    pass


class HolderWithoutAccessError(DomainError, code="draft_holder_without_access"):
    """This person could not open the draft."""


class TwoCustomersError(DomainError, code="draft_two_customers"):
    """A new customer and a known one at the same time."""


class NothingToRemindError(DomainError, code="draft_nothing_to_remind"):
    """Another worker was first, or the draft has changed in the meantime."""


class ResultTurnedOffError(DomainError, code="draft_result_turned_off"):
    """The part of the system that would keep the result is turned off for this person."""


class OtherPersonError(DomainError, code="draft_of_other_person"):
    """Written by one person, sent after another one has logged in to the same browser."""


class ReasonMissingError(DomainError, code="draft_reason_missing"):
    pass
