"""What the customer taps on the offer: one number and one address (docs/07 §5)."""

import pytest

from apps.offers.application.rules import COMPANY_EMAIL, COMPANY_PHONE
from core.settings.registry import InvalidSettingError


@pytest.mark.parametrize("phone", ["", "600 000 000", "+48 600-000-000", " 180000000 "])
def test_phone_is_one_number(phone: str) -> None:
    assert COMPANY_PHONE.read(phone) == phone.strip()


@pytest.mark.parametrize("phone", ["18 000 00 00 wew. 12", "600 000 000, 600 000 001", "biuro"])
def test_phone_that_would_call_somebody_else_is_refused(phone: str) -> None:
    with pytest.raises(InvalidSettingError):
        COMPANY_PHONE.read(phone)


@pytest.mark.parametrize("email", ["", "biuro@example.test", "biuro.b2b@poczta.example.test"])
def test_email_is_one_address(email: str) -> None:
    assert COMPANY_EMAIL.read(email) == email


@pytest.mark.parametrize(
    "email", ["biuro@example.test?bcc=x@example.test", "a@example.test, b@example.test", "biuro"]
)
def test_email_that_would_add_somebody_is_refused(email: str) -> None:
    with pytest.raises(InvalidSettingError):
        COMPANY_EMAIL.read(email)
