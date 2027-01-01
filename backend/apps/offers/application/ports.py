from dataclasses import dataclass, field
from typing import Protocol


class PdfRenderer(Protocol):
    def render(self, html: str) -> bytes:
        """One HTML page as a PDF. Opens no address and no file that the page names.

        Raises `PdfEngineMissingError` on a computer without the engine.
        """


@dataclass(frozen=True, slots=True, kw_only=True)
class Letter:
    # The same at every attempt, so a mail that went out twice is shown once.
    id: str
    to: str = field(repr=False)
    reply_to: str = field(repr=False)
    subject: str = field(repr=False)
    text: str = field(repr=False)
    file_name: str
    pdf: bytes = field(repr=False)


class Mailer(Protocol):
    def send(self, letter: Letter) -> None:
        """Raises `MailRefusedError` when there is no such address, and `MailUnavailableError`
        when it is worth trying again.
        """
