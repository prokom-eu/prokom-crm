from rest_framework.request import Request

from core.actions.application.context import Context
from core.auth.api.base import clock, own_account

KEY_HEADER = "Idempotency-Key"


def context_of(request: Request) -> Context:
    """The logged-in person, with the key that makes a repeated request act once."""
    key = request.headers.get(KEY_HEADER, "")
    return Context.for_person(own_account(request), clock=clock, idempotency_key=key)
