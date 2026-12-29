from core.domain.errors import DomainError


class NameMissingError(DomainError, code="customer_name_missing"):
    pass


class LineMissingError(DomainError, code="customer_line_missing"):
    pass


class NotYourLineError(DomainError, code="customer_not_your_line"):
    """A new card without a line of the person, or a line of others taken away from a card."""


class OwnerWithoutAccessError(DomainError, code="customer_owner_without_access"):
    """The owner could not open the card: a disabled account, no right or none of the lines."""


class CustomerChangedError(DomainError, code="customer_changed"):
    """Somebody has saved the card in the meantime; saving this one would undo their work."""


class CustomerClosedError(DomainError, code="customer_closed"):
    """Merged or archived."""


class NothingChangedError(DomainError, code="nothing_changed"):
    pass


class PersonEmptyError(DomainError, code="person_empty"):
    """No name, no phone and no e-mail: nobody would know who it is."""


class CityMissingError(DomainError, code="address_city_missing"):
    pass


class SameCardError(DomainError, code="customer_merge_same_card"):
    pass


class MergeCannotBeUndoneError(DomainError, code="customer_merge_too_late"):
    """Undone already, or the card has changed since then."""


class DuplicateDecidedError(DomainError, code="duplicate_already_decided"):
    pass


class ConsentExistsError(DomainError, code="consent_already_given"):
    """The same person, channel and purpose. A newer text needs the old consent taken back first."""


class ConsentWithdrawnError(DomainError, code="consent_already_withdrawn"):
    pass


class InvalidConsentError(DomainError, code="invalid_consent"):
    """From the future, older than taking the last one back, without a text or an address."""


class PointsAtItselfError(DomainError, code="customer_points_at_itself"):
    """The customer as its own payer, or as the one who recommended it."""
