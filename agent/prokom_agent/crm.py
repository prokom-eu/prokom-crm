"""The only way out of the company: batches sent to the CRM over HTTPS."""

import re
import ssl
from dataclasses import dataclass, field
from types import TracebackType
from typing import Self

import certifi
import httpx

from prokom_agent import VERSION
from prokom_agent.batches import Batch

_TIMEOUT = httpx.Timeout(30)
# The batch itself is wrong and the CRM says why. Sent again, it would get the same answer.
_REFUSED = frozenset({400, 409, 422})
_CODE = re.compile(r"[a-z][a-z0-9_]{0,59}")
# An answer of the CRM is one short object; anything longer comes from somebody else.
_LONGEST_ANSWER = 4096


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
            verify=_trust(),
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
            # why: a proxy on the way may say 200 to everything, and what we take for delivered
            # is deleted here.
            if _field(answer, "id") != str(batch.id):
                raise CrmUnavailableError("unexpected answer")
            return
        if answer.status_code == httpx.codes.UNAUTHORIZED:
            raise TokenRefusedError
        if answer.status_code == httpx.codes.REQUEST_ENTITY_TOO_LARGE:
            # It comes from the server in front of the CRM, so without a code of ours.
            raise BatchRefusedError("too_large")
        # why: without our code it is a wrongly set server that answers so to everything; the whole
        # queue would be set aside at once.
        if answer.status_code in _REFUSED and (code := _code_of(answer)):
            raise BatchRefusedError(code)
        raise CrmUnavailableError(f"HTTP {answer.status_code}")


def _trust() -> ssl.SSLContext:
    """Requires a certificate from a known authority, for this very address.

    why: `ssl.create_default_context` reads `SSLKEYLOGFILE`, and with that file whoever listens to
    the network reads the token.
    """
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(certifi.where())
    return context


def _code_of(answer: httpx.Response) -> str | None:
    """Only the short code goes further: the rest of the answer may repeat what was sent."""
    code = _field(answer, "code")
    return code if isinstance(code, str) and _CODE.fullmatch(code) else None


def _field(answer: httpx.Response, name: str) -> object:
    if len(answer.content) > _LONGEST_ANSWER:
        return None
    try:
        content = answer.json()
    except ValueError, RecursionError:
        return None
    return content.get(name) if isinstance(content, dict) else None
