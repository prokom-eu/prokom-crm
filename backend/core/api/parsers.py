from collections.abc import Mapping
from typing import Any

from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser


class SafeJSONParser(JSONParser):
    """Refuses JSON that is formally correct and breaks everything behind the parser."""

    def parse(
        self,
        stream: Any,
        media_type: str | None = None,
        parser_context: Mapping[str, Any] | None = None,
    ) -> Any:
        try:
            data = super().parse(stream, media_type, parser_context)
            _require_real_text(data)
        except (RecursionError, UnicodeEncodeError) as error:
            raise ParseError from error
        return data


def _require_real_text(data: Any) -> None:
    """Half of a character ("\\ud800") passes the parser, but cannot be stored or sent back."""
    if isinstance(data, str):
        data.encode()
    elif isinstance(data, dict):
        for name, value in data.items():
            _require_real_text(name)
            _require_real_text(value)
    elif isinstance(data, list):
        for item in data:
            _require_real_text(item)
