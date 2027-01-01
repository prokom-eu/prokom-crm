from smtplib import SMTPException, SMTPRecipientsRefused

from django.conf import settings
from django.core.mail import EmailMessage, get_connection

from apps.offers.application.errors import MailRefusedError, MailUnavailableError
from apps.offers.application.ports import Letter

_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# From this code on the server says "never", below it "not now".
_FOR_EVER = 500


class SmtpMailer:
    """One mailbox of the company, set by `MAIL_*` on the server (docs/20)."""

    def send(self, letter: Letter) -> None:
        sender = settings.DEFAULT_FROM_EMAIL
        message = EmailMessage(
            letter.subject,
            letter.text,
            sender,
            [letter.to],
            reply_to=[letter.reply_to],
            headers={"Message-ID": f"<{letter.id}@{sender.rstrip('>').rpartition('@')[2]}>"},
            attachments=[(letter.file_name, letter.pdf, "application/pdf")],
            connection=get_connection(_BACKEND),
        )
        try:
            message.send()
        except SMTPRecipientsRefused as error:
            # why `from None`: the text of the error holds the address of the customer.
            if all(code >= _FOR_EVER for code, _ in error.recipients.values()):
                raise MailRefusedError from None
            raise MailUnavailableError from None
        except SMTPException, OSError:
            raise MailUnavailableError from None
