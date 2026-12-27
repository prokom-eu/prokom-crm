import pytest
from django.test import RequestFactory

from core.actions.application.context import HumanOnlyError
from core.actions.application.idempotency import KeyReusedError, MissingKeyError
from core.api.problems import exception_handler
from core.domain.errors import DomainError


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (HumanOnlyError(permission="example.send"), 403, "human_only"),
        (MissingKeyError(), 400, "idempotency_key_missing"),
        (KeyReusedError(), 409, "idempotency_key_reused"),
    ],
)
def test_refusal_of_an_action_has_its_own_answer(
    error: DomainError, status: int, code: str
) -> None:
    request = RequestFactory().post("/")
    request.resolver_match = None

    response = exception_handler(error, {"request": request})

    assert response is not None
    assert (response.status_code, response.data["code"]) == (status, code)
    assert "example.send" not in str(response.data)
