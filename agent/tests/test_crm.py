import ssl
import threading
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from ipaddress import ip_address
from pathlib import Path
from typing import Any
from uuid import uuid7

import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from prokom_agent.batches import Batch
from prokom_agent.crm import (
    BatchRefusedError,
    Crm,
    CrmAddress,
    CrmUnavailableError,
    TokenRefusedError,
)

TOKEN = "example-token-of-one-computer"
ADDRESS = CrmAddress("https://crm.example.test", TOKEN)
BATCH = Batch(uuid7(), "customers", 1, b'{"records":[]}')


def crm_that_answers(answer: httpx.Response, seen: list[httpx.Request] | None = None) -> Crm:
    def handle(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        return answer

    return Crm(ADDRESS, transport=httpx.MockTransport(handle))


def test_batch_goes_to_the_crm_with_the_token_in_the_header() -> None:
    seen: list[httpx.Request] = []

    crm_that_answers(httpx.Response(201, json={"id": str(BATCH.id)}), seen).send(BATCH)

    [request] = seen
    assert str(request.url) == "https://crm.example.test/api/bridge/v1/batches"
    assert request.headers["Authorization"] == f"Bearer {TOKEN}"
    assert request.headers["User-Agent"].startswith("prokom-agent/")
    assert request.content == BATCH.body


def test_wrong_token_is_told_apart() -> None:
    with pytest.raises(TokenRefusedError):
        crm_that_answers(httpx.Response(401)).send(BATCH)


@pytest.mark.parametrize("status", [400, 409, 422])
def test_refused_batch_gives_the_code_of_the_crm(status: int) -> None:
    answer = httpx.Response(status, json={"code": "unknown_batch_format", "detail": "Hotel"})

    with pytest.raises(BatchRefusedError) as refused:
        crm_that_answers(answer).send(BATCH)

    assert refused.value.code == "unknown_batch_format"


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(400, text="<html>"),
        httpx.Response(400, json=["Hotel"]),
        httpx.Response(400, json={"code": "Hotel Halny, 1111111111"}),
        httpx.Response(400, json={"code": "x" * 100}),
        httpx.Response(400, json={"code": "Kowalski"}),
        httpx.Response(400, json={"code": "too_long", "detail": "x" * 5000}),
        httpx.Response(400, text="[" * 4000),
        httpx.Response(400, text="1" * 4096 + "0"),
        httpx.Response(400, content=b"\xff"),
    ],
)
def test_refusal_without_our_code_says_nothing_about_the_batch(answer: httpx.Response) -> None:
    """A wrongly set server answers so to everything; the whole queue would be set aside."""
    with pytest.raises(CrmUnavailableError) as later:
        crm_that_answers(answer).send(BATCH)

    assert str(later.value) == "HTTP 400"


def test_too_large_batch_does_not_hold_back_the_others() -> None:
    with pytest.raises(BatchRefusedError, match="too_large"):
        crm_that_answers(httpx.Response(413, text="<html>")).send(BATCH)


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(200, text="<html>Zaloguj się</html>"),
        httpx.Response(201, json={"id": str(uuid7())}),
        httpx.Response(204),
    ],
)
def test_success_that_does_not_name_the_batch_does_not_count(answer: httpx.Response) -> None:
    with pytest.raises(CrmUnavailableError):
        crm_that_answers(answer).send(BATCH)


def test_connection_checks_the_server_keeps_no_keys_and_does_not_wait_for_ever(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    keys = tmp_path / "keys.log"
    monkeypatch.setenv("SSLKEYLOGFILE", str(keys))
    given: dict[str, Any] = {}
    monkeypatch.setattr(httpx, "Client", lambda **options: given.update(options))

    Crm(ADDRESS)

    assert given["timeout"].read == 30
    context = given["verify"]
    assert context.keylog_filename is None
    assert not keys.exists()
    assert (context.check_hostname, context.verify_mode) == (True, ssl.CERT_REQUIRED)
    assert context.minimum_version >= ssl.TLSVersion.TLSv1_2


@pytest.mark.parametrize("status", [302, 403, 404, 408, 429, 500, 503])
def test_other_answers_mean_later(status: int) -> None:
    """A redirect too: the token goes to no other address."""
    seen: list[httpx.Request] = []
    answer = httpx.Response(status, headers={"Location": "https://elsewhere.example.test"})

    with pytest.raises(CrmUnavailableError):
        crm_that_answers(answer, seen).send(BATCH)

    assert len(seen) == 1


def test_token_never_shows_when_something_is_printed() -> None:
    assert TOKEN not in repr(ADDRESS)
    assert "records" not in repr(BATCH)


class Accepting(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        self.server.reached = True  # type: ignore[attr-defined]  # why: a flag for the test
        self.send_response(201)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002 why: the library
        pass


@pytest.fixture
def server_with_own_certificate(tmp_path: Path) -> Iterator[HTTPServer]:
    """Somebody between the company and the CRM who signed the certificate alone."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "127.0.0.1")])
    now = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(1)
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    pem = tmp_path / "server.pem"
    pem.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        + certificate.public_bytes(serialization.Encoding.PEM)
    )
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(pem)
    server = HTTPServer(("127.0.0.1", 0), Accepting)
    server.reached = False  # type: ignore[attr-defined]  # why: as above
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
    thread.start()
    yield server
    server.shutdown()
    thread.join()
    server.server_close()


def test_connection_needs_a_certificate_that_the_computer_trusts(
    server_with_own_certificate: HTTPServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # A variable of the computer cannot make the program trust it either.
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp_path / "server.pem"))
    port = server_with_own_certificate.server_address[1]

    with (
        Crm(CrmAddress(f"https://127.0.0.1:{port}", TOKEN)) as crm,
        pytest.raises(CrmUnavailableError, match="ConnectError"),
    ):
        crm.send(BATCH)

    assert not server_with_own_certificate.reached  # type: ignore[attr-defined]  # why: as above
