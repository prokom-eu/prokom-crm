from core.domain.errors import DomainError


class DraftTooLongError(DomainError, code="draft_too_long"):
    pass


class DraftClosedError(DomainError, code="draft_closed"):
    """Somebody has already decided about it."""


class DraftChangedError(DomainError, code="draft_changed"):
    """Somebody else has saved it since the person opened it."""


class DraftUnchangedError(DomainError, code="draft_unchanged"):
    pass


class HolderWithoutAccessError(DomainError, code="draft_holder_without_access"):
    """This person could not open the draft."""


class ReasonMissingError(DomainError, code="draft_reason_missing"):
    pass
