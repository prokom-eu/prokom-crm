import pickle

import pytest

from core.domain.errors import DomainError


class OfferExpiredError(DomainError, code="offer_expired"):
    """The customer opened an offer after its last day."""


def test_error_carries_its_code_and_data() -> None:
    error = OfferExpiredError(days=3)

    assert error.code == "offer_expired"
    assert error.details == {"days": 3}


def test_error_names_its_code_and_data_in_the_message() -> None:
    assert str(OfferExpiredError(days=3)) == "offer_expired: {'days': 3}"


def test_error_without_a_code_cannot_be_defined() -> None:
    with pytest.raises(TypeError, match="code"):
        type("Nameless", (DomainError,), {})


def test_error_survives_the_way_back_from_a_worker() -> None:
    restored = pickle.loads(pickle.dumps(OfferExpiredError(days=3)))  # noqa: S301 why: own data

    assert (restored.code, restored.details) == ("offer_expired", {"days": 3})
