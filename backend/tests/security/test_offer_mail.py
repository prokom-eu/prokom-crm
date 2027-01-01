"""What a mail with an offer gives away, and how it leaves (KA 1 and 4 of step 1.16)."""

import importlib
import smtplib
import ssl
from dataclasses import replace
from email import message_from_bytes, policy
from email.message import EmailMessage
from typing import Any, ClassVar

import pytest
from celery.exceptions import SoftTimeLimitExceeded
from django.core.exceptions import ImproperlyConfigured

from apps.offers.application.dto import CostsData
from apps.offers.application.errors import MailLostError, MailUnavailableError
from apps.offers.application.mailing import MailData, mail_draft
from apps.offers.application.ports import Letter
from apps.offers.domain.mailing import WhyNotMailed
from apps.offers.infrastructure.smtp_mailer import SmtpMailer
from apps.offers.models import OfferMail
from apps.offers.tests.builders import copied, mail_waiting, offer_in, saying, write
from core.domain.lines import BusinessLine
from tests.company import ANNA, boss, customer
from tests.goods import pln, product
from tests.work import give_customer, led_by

SECRETS = ("123.45", "123,45", "26.55", "17.70", "Hurtownia Tajna", "Rabat tajny", "Po południu")
LETTER = Letter(
    id="01a2d338-0000-7000-8000-000000000001",
    to="klient@example.test",
    reply_to="anna@example.test",
    subject="Oferta na kamery: zażółć",
    text="Dzień dobry, zażółć gęślą jaźń.",
    file_name="Oferta BIZ-2027-01-007.pdf",
    pdf=b"%PDF-1.7 made up",
)


@pytest.mark.django_db
def test_ready_text_says_nothing_of_ours() -> None:
    buyer = customer("Karczma", BusinessLine.BUSINESS, person=ANNA, how_to_talk="Po południu")
    case = led_by(boss(), BusinessLine.BUSINESS)
    give_customer(case.pk, buyer.pk)
    known = offer_in(case.pk)
    costs = CostsData(purchase_net=pln("123.45"), supplier="Hurtownia Tajna", note="Rabat tajny")
    write(boss(), known, saying(copied(product("Kamera").pk, costs=costs)))

    shown = mail_draft(boss(), known.pk, 1)

    said = f"{shown.subject}\n{shown.text}"
    assert known.number in said
    assert not [one for one in SECRETS if one in said]


@pytest.mark.django_db
def test_neither_the_database_nor_a_printed_object_opens_the_offer() -> None:
    mail = mail_waiting()
    kept = str(OfferMail.objects.values().get())

    assert "/oferta/" not in kept
    for one in (mail, MailData(to=mail.to, subject=mail.subject, text=mail.text), LETTER):
        assert "klient@" not in repr(one)
        assert "Dzień dobry" not in repr(one)


class FakeServer:
    """What Django asks of `smtplib.SMTP`. Nothing leaves the computer."""

    told: ClassVar[list[str]] = []
    got: ClassVar[list[tuple[str, list[str], bytes]]] = []
    answer: ClassVar[Exception | None] = None
    at_the_door: ClassVar[Exception | None] = None
    at_the_end: ClassVar[Exception | None] = None

    def __init__(self, host: str, port: int, **options: Any) -> None:
        self.told.append(f"{host}:{port} {options.get('timeout')}")
        self.sock = self

    def settimeout(self, seconds: int) -> None:
        self.told.append(f"then {seconds}")

    def starttls(self, *, context: ssl.SSLContext) -> None:
        # Without these two anybody on the way could pretend to be the mailbox.
        assert (context.check_hostname, context.verify_mode) == (True, ssl.CERT_REQUIRED)
        self.told.append("starttls")

    def login(self, user: str, _password: str) -> None:
        self.told.append(f"login {user}")
        if self.at_the_door:
            raise self.at_the_door

    def sendmail(self, sender: str, to: list[str], message: bytes, *_options: Any) -> None:
        if self.answer:
            raise self.answer
        self.got.append((sender, to, message))

    def quit(self) -> None:
        if self.at_the_end:
            raise self.at_the_end

    def close(self) -> None: ...


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch, settings: Any) -> type[FakeServer]:
    settings.EMAIL_HOST, settings.EMAIL_PORT = "smtp.example.test", 587
    settings.EMAIL_HOST_USER, settings.EMAIL_USE_TLS = "oferty", True
    settings.EMAIL_HOST_PASSWORD = "made-up"  # pragma: allowlist secret
    settings.EMAIL_TIMEOUT = 120
    settings.DEFAULT_FROM_EMAIL = "PRO-KOM <oferty@example.test>"
    monkeypatch.setattr(smtplib, "SMTP", FakeServer)
    monkeypatch.setattr(FakeServer, "told", [])
    monkeypatch.setattr(FakeServer, "got", [])
    return FakeServer


def test_mail_goes_encrypted_to_one_person(server: type[FakeServer]) -> None:
    SmtpMailer().send(LETTER)

    assert server.told == ["smtp.example.test:587 15", "starttls", "login oferty", "then 120"]
    ((sender, to, raw),) = server.got
    assert (sender, to) == ("PRO-KOM <oferty@example.test>", ["klient@example.test"])
    message = message_from_bytes(raw, _class=EmailMessage, policy=policy.default)
    assert (message["To"], message["Reply-To"]) == ("klient@example.test", "anna@example.test")
    assert message["Subject"] == LETTER.subject
    assert message["Message-ID"] == f"<{LETTER.id}@example.test>"
    (body, file) = message.iter_parts()
    assert body.get_content().strip() == LETTER.text
    assert (file.get_filename(), file.get_content()) == (LETTER.file_name, LETTER.pdf)


REFUSED = {"klient@example.test": (550, b"no such user klient@example.test")}
LATER = {"klient@example.test": (451, b"try later")}
REJECTED = WhyNotMailed.REJECTED


@pytest.mark.parametrize(
    ("where", "answer", "why"),
    [
        ("answer", smtplib.SMTPRecipientsRefused(REFUSED), WhyNotMailed.ADDRESS),
        ("answer", smtplib.SMTPRecipientsRefused(LATER), None),
        ("answer", smtplib.SMTPDataError(552, b"too big for klient@example.test"), REJECTED),
        ("answer", smtplib.SMTPDataError(451, b"later, klient@example.test"), None),
        ("answer", smtplib.SMTPSenderRefused(550, b"no", "oferty@example.test"), REJECTED),
        # The server may have taken the mail before it went silent, so nobody sends it again.
        ("answer", smtplib.SMTPServerDisconnected("klient@example.test"), WhyNotMailed.UNKNOWN),
        ("answer", TimeoutError(), WhyNotMailed.UNKNOWN),
        ("answer", smtplib.SMTPDataError(252, b"maybe"), WhyNotMailed.UNKNOWN),
        ("answer", smtplib.SMTPDataError(-1, b""), WhyNotMailed.UNKNOWN),
        ("answer", SoftTimeLimitExceeded(), WhyNotMailed.UNKNOWN),
        ("at_the_door", smtplib.SMTPAuthenticationError(535, b"wrong"), None),
        ("at_the_door", TimeoutError(), None),
    ],
)
def test_trouble_with_the_server_names_nobody(
    server: type[FakeServer],
    monkeypatch: pytest.MonkeyPatch,
    where: str,
    answer: Exception,
    why: WhyNotMailed | None,
) -> None:
    monkeypatch.setattr(server, where, answer)

    with pytest.raises((MailLostError, MailUnavailableError)) as caught:
        SmtpMailer().send(LETTER)

    assert getattr(caught.value, "why", None) == why
    assert "klient@" not in str(caught.value)
    assert caught.value.__suppress_context__


def test_mail_that_cannot_be_written_down_is_not_tried_for_hours(server: type[FakeServer]) -> None:
    with pytest.raises(MailLostError) as caught:
        SmtpMailer().send(replace(LETTER, to="klient@example.test\nBcc: x@example.test"))

    assert caught.value.why == REJECTED
    assert server.told == []


def test_mail_that_was_taken_counts_even_when_the_goodbye_fails(
    server: type[FakeServer], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(server, "at_the_end", smtplib.SMTPResponseException(421, b"busy"))

    SmtpMailer().send(LETTER)

    assert len(server.got) == 1


def test_production_mails_only_from_a_mailbox_that_is_set_and_always_encrypted(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> None:
    monkeypatch.delenv("MAIL_HOST", raising=False)
    prod = request.getfixturevalue("prod")
    assert prod.MAILER_ADAPTER == ""

    known = {"HOST": "smtp.example.test", "USER": "oferty", "FROM": "oferty@example.test"}
    for name, value in {**known, "PASSWORD": "made-up"}.items():  # pragma: allowlist secret
        monkeypatch.setenv(f"MAIL_{name}", value)
    for port, is_ssl in (("587", False), ("465", True)):
        monkeypatch.setenv("MAIL_PORT", port)
        prod = importlib.reload(prod)
        assert prod.MAILER_ADAPTER.endswith("SmtpMailer")
        assert (is_ssl, not is_ssl) == (prod.EMAIL_USE_SSL, prod.EMAIL_USE_TLS)


@pytest.mark.parametrize("empty", ["MAIL_USER", "MAIL_PASSWORD", "MAIL_FROM"])
def test_production_does_not_start_with_half_a_mailbox(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest, empty: str
) -> None:
    for name in ("MAIL_HOST", "MAIL_USER", "MAIL_PASSWORD", "MAIL_FROM"):
        monkeypatch.setenv(name, "" if name == empty else "oferty@example.test")

    with pytest.raises(ImproperlyConfigured, match=empty):
        request.getfixturevalue("prod")
