"""The address as squares for a phone. Drawn as one path, so the template needs no ready HTML."""

from dataclasses import dataclass

import segno

# The empty frame without which a phone does not see the code.
_FRAME = 4


@dataclass(frozen=True, slots=True)
class QrCode:
    size: int
    path: str


def qr_of(address: str) -> QrCode:
    rows = segno.make_qr(address, error="m").matrix
    path = "".join(
        f"M{x + _FRAME} {y + _FRAME}h1v1h-1z"
        for y, row in enumerate(rows)
        for x, is_dark in enumerate(row)
        if is_dark
    )
    return QrCode(size=len(rows) + 2 * _FRAME, path=path)
