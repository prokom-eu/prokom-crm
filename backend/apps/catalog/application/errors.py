from core.domain.errors import DomainError


class CatalogNameMissingError(DomainError, code="catalog_name_missing"):
    pass


class UnitMissingError(DomainError, code="catalog_unit_missing"):
    pass


class CatalogChangedError(DomainError, code="catalog_changed"):
    """Somebody has saved it in the meantime; saving this one would undo their work."""


class CatalogUnchangedError(DomainError, code="catalog_unchanged"):
    pass


class InvalidAmountOfMoneyError(DomainError, code="catalog_invalid_amount"):
    """Below zero."""


class PriceEndsTooEarlyError(DomainError, code="purchase_price_ends_too_early"):
    pass


class ServiceNotInPolishMoneyError(DomainError, code="service_not_in_pln"):
    """The price list is in one currency, so it does not say which one."""


class RateInThePastError(DomainError, code="service_rate_in_the_past"):
    """It would change what the price list said on a day that has already passed."""


class BundleNameTakenError(DomainError, code="bundle_name_taken"):
    pass


class BundleEmptyError(DomainError, code="bundle_empty"):
    pass


class BundleItemError(DomainError, code="bundle_item_invalid"):
    """Not one thing, an unknown one, or without a quantity."""


class InternalParameterError(DomainError, code="internal_parameter"):
    """A purchase price or a supplier among the parameters, which everybody sees."""


class InvalidImportError(DomainError, code="catalog_import_invalid"):
    """Carries `reasons`: the row, counted from one, and the code of what is wrong with it.

    Nothing from the file has been saved.
    """
