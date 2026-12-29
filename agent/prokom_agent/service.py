"""One round of work: read what is due, then send everything that waits, oldest first."""

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

from prokom_agent.batches import LARGEST_BATCH, Batch, Source, pack
from prokom_agent.crm import BatchRefusedError, CrmUnavailableError, TokenRefusedError
from prokom_agent.outbox import Outbox, Position

log = logging.getLogger("prokom_agent")

READ_EVERY = timedelta(days=1)
# Time to update the CRM or the program; personal data must not lie here for ever (docs/08 §2).
KEEP_REFUSED = timedelta(days=30)
_SHORTEST_BREAK = timedelta(minutes=1)
_LONGEST_BREAK = timedelta(minutes=30)
BETWEEN_ROUNDS = timedelta(minutes=5)


class Channel(Protocol):
    def send(self, batch: Batch) -> None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class Agent:
    sources: Sequence[Source]
    outbox: Outbox
    crm: Channel
    now: Callable[[], datetime]
    new_id: Callable[[], UUID]

    def work(self) -> bool:
        """One round. False: the CRM could not be reached, so the next one has to wait longer."""
        if dropped := self.outbox.drop_refused(before=self.now() - KEEP_REFUSED):
            log.error("refused_too_long_ago dropped=%d", dropped)
        # why: what waits goes first. Without the CRM nothing new is read, so customers' data does
        # not pile up on this computer; the source is read later from the same place.
        if not self._send():
            return False
        for source in self.sources:
            self._read(source)
        return self._send()

    def _read(self, source: Source) -> None:
        position = self.outbox.position(source.kind)
        if position and position.read_at and self.now() - position.read_at < READ_EVERY:
            return
        cursor, records, is_last = position.cursor if position else None, 0, False
        try:
            while not is_last:
                page = source.read(cursor, LARGEST_BATCH)
                cursor, is_last = page.cursor, page.is_last
                records += len(page.records)
                self.outbox.add(
                    pack(self.new_id(), source, page.records),
                    Position(cursor, self.now() if is_last else None),
                )
        except Exception as error:  # noqa: BLE001 why: one broken source must not stop the others
            # why: only the name of the error; its message may quote a record.
            log.error("read_failed kind=%s error=%s", source.kind, type(error).__name__)  # noqa: TRY400
        else:
            log.info("read kind=%s records=%d", source.kind, records)

    def _send(self) -> bool:
        if self.outbox.next_waiting() is None:
            return True
        sent = records = 0
        reached = True
        while (batch := self.outbox.next_waiting()) is not None:
            try:
                self.crm.send(batch)
            except BatchRefusedError as error:
                self.outbox.set_aside(batch, reason=error.code, at=self.now())
                log.error("batch_refused id=%s kind=%s code=%s", batch.id, batch.kind, error.code)  # noqa: TRY400
                continue
            except TokenRefusedError:
                log.error("token_refused")  # noqa: TRY400
                reached = False
                break
            except CrmUnavailableError as error:
                log.warning("crm_unavailable reason=%s", error)
                reached = False
                break
            self.outbox.forget(batch)
            sent += 1
            records += batch.size
        waiting, refused = self.outbox.counts()
        log.info(
            "sent batches=%d records=%d waiting=%d refused=%d", sent, records, waiting, refused
        )
        return reached


def break_after(failures: int) -> timedelta:
    """Longer after each failed round, so a CRM that has just come back is not flooded."""
    if failures == 0:
        return BETWEEN_ROUNDS
    return min(_SHORTEST_BREAK * 2 ** min(failures - 1, 10), _LONGEST_BREAK)
