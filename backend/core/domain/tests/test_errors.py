import pickle

import pytest

from core.domain.errors import DomainError


class OfferExpiredError(DomainError, code="offer_expired"):
    """The customer opened an offer after its last day."""


def test_error_carries_its_code_and_data() -> None:
    error = OfferExpiredError(days=3)

    assert error.code == "offer_expired"
    assert error.details == {"days": 3}


def test_message_names_the_data_but_never_shows_it() -> None:
    """Messages end up in logs, and masking does not know every way to write a phone number."""
    message = str(OfferExpiredError(phone="\n600100200", days=3))

    assert message == "offer_expired (phone, days)"


def test_error_without_a_code_cannot_be_defined() -> None:
    with pytest.raises(TypeError, match="code"):
        type("Nameless", (DomainError,), {})


def test_plain_domain_error_has_a_code_too() -> None:
    assert str(DomainError(days=3)) == "domain_error (days)"


def test_error_survives_the_way_back_from_a_worker() -> None:
    restored = pickle.loads(pickle.dumps(OfferExpiredError(days=3)))  # noqa: S301 why: own data

    assert (restored.code, restored.details) == ("offer_expired", {"days": 3})
