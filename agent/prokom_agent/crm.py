"""The only way out of the company: batches sent to the CRM over HTTPS."""

import json
from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

import httpx

from prokom_agent import VERSION
from prokom_agent.batches import Batch

_TIMEOUT = httpx.Timeout(30)
# The batch itself is wrong. Sent again, it would get the same answer.
_REFUSED = frozenset({400, 409, 413, 422})
_LONGEST_CODE = 60


class CrmUnavailableError(Exception):
    """No answer or one that says nothing about the batch: it has to be sent again later."""


class TokenRefusedError(Exception):
    """Wrong or withdrawn token: nothing will get through until somebody gives a new one."""


class BatchRefusedError(Exception):
    """The CRM will not accept this batch. `code` comes from its answer."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class CrmAddress:
    # Always https; the settings of the program check it.
    url: str
    token: str = field(repr=False)


class Crm:
    def __init__(
        self, address: CrmAddress, *, transport: httpx.BaseTransport | None = None
    ) -> None:
        # why: `trust_env` would let a variable or a `.netrc` file of the computer change where
        # the token goes or which certificates are trusted. A redirect is not followed either.
        self._client = httpx.Client(
            base_url=address.url,
            headers={
                "Authorization": f"Bearer {address.token}",
                "Content-Type": "application/json",
                "User-Agent": f"prokom-agent/{VERSION}",
            },
            timeout=_TIMEOUT,
            transport=transport,
            trust_env=False,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._client.close()

    def send(self, batch: Batch) -> None:
        try:
            answer = self._client.post("/api/bridge/v1/batches", content=batch.body)
        except httpx.HTTPError as error:
            # why: `from None`, because the message of the library may quote the request.
            raise CrmUnavailableError(type(error).__name__) from None
        if answer.is_success:
            return
        if answer.status_code == httpx.codes.UNAUTHORIZED:
            raise TokenRefusedError
        if answer.status_code in _REFUSED:
            raise BatchRefusedError(_code_of(answer))
        raise CrmUnavailableError(f"HTTP {answer.status_code}")


def _code_of(answer: httpx.Response) -> str:
    """Only the short code goes further: the rest of the answer may repeat what was sent."""
    try:
        code = answer.json().get("code")
    except json.JSONDecodeError, UnicodeDecodeError, AttributeError:
        code = None
    is_a_code = isinstance(code, str) and code.isidentifier() and len(code) <= _LONGEST_CODE
    return code if is_a_code else f"http_{answer.status_code}"
