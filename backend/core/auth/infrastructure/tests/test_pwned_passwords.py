"""The adapter against answers in the format of the real service; nothing leaves the computer."""

import httpx
import pytest

from core.auth.application.ports import BreachCheckUnavailableError
from core.auth.infrastructure.pwned_passwords import PwnedPasswords

# SHA-1 of "password" is 5BAA6 1E4C9B93F3F0682250B6CF8331B7EE68FD8.
ANSWER = "1D2DA4053E34E76F6576ED1DA63134B5E2A:2\r\n1E4C9B93F3F0682250B6CF8331B7EE68FD8:9545824\r\n"


def service(status: int = 200, text: str = ANSWER) -> tuple[PwnedPasswords, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def answer(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status, text=text)

    return PwnedPasswords(httpx.MockTransport(answer)), requests


def test_password_from_a_breach_is_recognised() -> None:
    assert service()[0].contains("password")


def test_password_outside_breaches_is_accepted() -> None:
    assert not service()[0].contains("another password")


def test_padding_added_by_the_service_is_not_a_breach() -> None:
    padded = "1E4C9B93F3F0682250B6CF8331B7EE68FD8:0\r\n"

    assert not service(text=padded)[0].contains("password")


def test_only_five_characters_of_the_hash_leave_the_system() -> None:
    passwords, requests = service()

    passwords.contains("password")

    (request,) = requests
    assert str(request.url) == "https://api.pwnedpasswords.com/range/5BAA6"
    assert request.headers["Add-Padding"] == "true"
    assert request.content == b""


@pytest.mark.parametrize("status", [302, 429, 500])
def test_answer_other_than_success_is_not_taken_for_a_safe_password(status: int) -> None:
    with pytest.raises(BreachCheckUnavailableError):
        service(status)[0].contains("password")


def test_unreachable_service_is_not_taken_for_a_safe_password() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("slow", request=request)

    with pytest.raises(BreachCheckUnavailableError):
        PwnedPasswords(httpx.MockTransport(refuse)).contains("password")
