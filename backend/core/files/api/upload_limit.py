"""A limit on the whole body, before anybody reads it.

The check of CSRF reads the form, and it runs before logging in. Without this limit a stranger
could fill the disk of the server with one request.
"""

from typing import Any

from django.core.files.uploadhandler import FileUploadHandler
from rest_framework.exceptions import APIException

from core.files.application.adding import LARGEST_FILE

# One file and a little place for the other fields of the form.
LARGEST_BODY = LARGEST_FILE + 64 * 1024


class BodyTooLarge(APIException):
    status_code = 413
    default_detail = "Plik jest za duży."
    default_code = "too_large"


class LimitedUploadHandler(FileUploadHandler):
    """The first on the list; it only refuses, and the next ones keep the bytes."""

    def handle_raw_input(
        self,
        input_data: Any,  # noqa: ARG002 why: Django signature
        META: dict[str, str],  # noqa: ARG002, N803 why: as above
        content_length: int,
        boundary: str,  # noqa: ARG002 why: as above
        encoding: str | None = None,  # noqa: ARG002 why: as above
    ) -> None:
        if content_length > LARGEST_BODY:
            raise BodyTooLarge

    def receive_data_chunk(self, raw_data: bytes, start: int) -> bytes:  # noqa: ARG002 why: as above
        return raw_data

    def file_complete(self, file_size: int) -> None:  # noqa: ARG002 why: as above
        return None
