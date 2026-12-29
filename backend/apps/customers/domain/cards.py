from enum import StrEnum


class CustomerKind(StrEnum):
    COMPANY = "COMPANY"
    PERSON = "PERSON"
    INSTITUTION = "INSTITUTION"


class CustomerState(StrEnum):
    ACTIVE = "ACTIVE"
    MERGED = "MERGED"
    ARCHIVED = "ARCHIVED"


class CustomerSource(StrEnum):
    """How they heard about us."""

    REFERRAL = "REFERRAL"
    WEBSITE = "WEBSITE"
    PHONE = "PHONE"
    SHOP = "SHOP"
    IMPORT = "IMPORT"
    UNKNOWN = "UNKNOWN"


class AddressKind(StrEnum):
    HEADQUARTERS = "HEADQUARTERS"
    DELIVERY = "DELIVERY"
    INSTALLATION = "INSTALLATION"


class DuplicateReason(StrEnum):
    NIP = "NIP"
    PHONE = "PHONE"
    EMAIL = "EMAIL"
    NAME = "NAME"


class DuplicateDecision(StrEnum):
    SAME = "SAME"
    SEPARATE = "SEPARATE"


class ConsentChannel(StrEnum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    PHONE = "PHONE"
    PORTAL = "PORTAL"


class ConsentPurpose(StrEnum):
    """An address given to get an offer is a consent to neither of them."""

    ADVERTISING = "ADVERTISING"
    REMINDERS = "REMINDERS"


class ConsentSource(StrEnum):
    """How the person said yes."""

    IN_PERSON = "IN_PERSON"
    BY_PHONE = "BY_PHONE"
    IN_WRITING = "IN_WRITING"
    BY_EMAIL = "BY_EMAIL"
    WEBSITE = "WEBSITE"
    PORTAL = "PORTAL"


class ExternalSystem(StrEnum):
    SUBIEKT = "SUBIEKT"
    SEKAFI = "SEKAFI"
    PROKOMSERWIS = "PROKOMSERWIS"
