from dataclasses import dataclass, field
from typing import Protocol


class PdfRenderer(Protocol):
    def render(self, html: str) -> bytes:
        """One HTML page as a PDF. Opens no address and no file that the page names.

        Raises `PdfEngineMissingError` on a computer without the engine.
        """


@dataclass(frozen=True, slots=True, kw_only=True)
class Letter:
    # The same at every attempt. Many mailboxes then show a mail that came twice only once.
    id: str
    to: str = field(repr=False)
    # Empty: the answer goes to the mailbox that sends.
    reply_to: str = field(repr=False)
    subject: str = field(repr=False)
    text: str = field(repr=False)
    file_name: str
    pdf: bytes = field(repr=False)


class Mailer(Protocol):
    def send(self, letter: Letter) -> None:
        """Raises `MailUnavailableError` only when the mail surely has not gone out and may be sent
        again. Everything else that goes wrong is a `MailLostError`.
        """
