from collections.abc import Iterator
from contextlib import contextmanager, suppress
from smtplib import (
    SMTPDataError,
    SMTPException,
    SMTPRecipientsRefused,
    SMTPSenderRefused,
)

from django.conf import settings
from django.core.mail import EmailMessage, get_connection

from apps.offers.application.errors import MailLostError, MailUnavailableError
from apps.offers.application.ports import Letter
from apps.offers.domain.mailing import WhyNotMailed

_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# From this code on the server says "never", below it "not now".
_FOR_EVER = 500


class SmtpMailer:
    """One mailbox of the company, set by `MAIL_*` on the server (docs/16, K7)."""

    def send(self, letter: Letter) -> None:
        connection = get_connection(_BACKEND)
        try:
            with _nothing_sent_yet():
                connection.open()
            with _mail_in_hand():
                connection.send_messages([_message(letter)])
        finally:
            # why: the server has the mail by now, so a broken goodbye changes nothing.
            with suppress(SMTPException, OSError):
                connection.close()


def _message(letter: Letter) -> EmailMessage:
    sender = settings.DEFAULT_FROM_EMAIL
    return EmailMessage(
        letter.subject,
        letter.text,
        sender,
        [letter.to],
        reply_to=[letter.reply_to] if letter.reply_to else None,
        headers={"Message-ID": f"<{letter.id}@{sender.rstrip('>').rpartition('@')[2]}>"},
        attachments=[(letter.file_name, letter.pdf, "application/pdf")],
    )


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
    except SMTPException, OSError:
        raise MailLostError(WhyNotMailed.UNKNOWN) from None


def _answer(code: int, why: WhyNotMailed) -> MailLostError | MailUnavailableError:
    return MailLostError(why) if code >= _FOR_EVER else MailUnavailableError()
