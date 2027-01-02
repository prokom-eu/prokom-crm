from collections.abc import Iterator
from contextlib import contextmanager, suppress
from smtplib import (
    SMTPDataError,
    SMTPException,
    SMTPRecipientsRefused,
    SMTPSenderRefused,
)

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.mail.backends.smtp import EmailBackend

from apps.offers.application.errors import MailLostError, MailUnavailableError
from apps.offers.application.ports import Letter
from apps.offers.domain.mailing import WhyNotMailed

# What the server says: "not now", and from the second number on "never".
_NOT_NOW, _NEVER = 400, 500
# why: a dead server should not keep a worker for long. Once it talks, `EMAIL_TIMEOUT` counts,
# because it may look through the file for a while.
_KNOCKING_SECONDS = 15


class SmtpMailer:
    """One mailbox of the company, set by `MAIL_*` on the server (docs/16, K7)."""

    def send(self, letter: Letter) -> None:
        message = _message(letter)
        connection = EmailBackend(timeout=_KNOCKING_SECONDS)
        try:
            with _nothing_sent_yet():
                connection.open()
                if (server := connection.connection) and server.sock:
                    server.sock.settimeout(settings.EMAIL_TIMEOUT)
            with _mail_in_hand():
                connection.send_messages([message])
        finally:
            # why: the server has the mail by now, so a broken goodbye changes nothing.
            with suppress(SMTPException, OSError):
                connection.close()


def _message(letter: Letter) -> EmailMessage:
    sender = settings.DEFAULT_FROM_EMAIL
    message = EmailMessage(
        letter.subject,
        letter.text,
        sender,
        [letter.to],
        reply_to=[letter.reply_to] if letter.reply_to else None,
        headers={"Message-ID": f"<{letter.id}@{sender.rstrip('>').rpartition('@')[2]}>"},
        attachments=[(letter.file_name, letter.pdf, "application/pdf")],
    )
    try:
        message.message()
    except ValueError:
        # Written down already here, so a broken one never looks like a broken mailbox.
        raise MailLostError(WhyNotMailed.REJECTED) from None
    return message


@contextmanager
def _nothing_sent_yet() -> Iterator[None]:
    try:
        yield
    except SMTPException, OSError:
        raise MailUnavailableError from None


@contextmanager
def _mail_in_hand() -> Iterator[None]:
    """why `from None`: the text of such an error holds the address of the customer."""
    try:
        yield
    except SMTPRecipientsRefused as error:
        codes = [code for code, _ in error.recipients.values()]
        raise _answer(min(codes), WhyNotMailed.ADDRESS) from None
    except (SMTPDataError, SMTPSenderRefused) as error:
        raise _answer(error.smtp_code, WhyNotMailed.REJECTED) from None
    except Exception:  # noqa: BLE001 why: the server may have the mail, whatever has broken here
        raise MailLostError(WhyNotMailed.UNKNOWN) from None


def _answer(code: int, why: WhyNotMailed) -> MailLostError | MailUnavailableError:
    if code >= _NEVER:
        return MailLostError(why)
    return MailUnavailableError() if code >= _NOT_NOW else MailLostError(WhyNotMailed.UNKNOWN)
