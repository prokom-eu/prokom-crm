"""A lock on a name, for a row that may not exist yet, so there is nothing to lock in its table."""

from hashlib import blake2b

from django.db import connection


class LockOutsideTransactionError(RuntimeError):
    """The lock would be gone before the change it should protect."""


def lock_name(name: str) -> None:
    """Whoever locks the same name waits until this transaction ends."""
    if not connection.in_atomic_block:
        raise LockOutsideTransactionError(name)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [_number(name)])


def try_lock_name(name: str) -> bool:
    """Waits for nobody: False when somebody else holds the name."""
    if not connection.in_atomic_block:
        raise LockOutsideTransactionError(name)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [_number(name)])
        return bool(cursor.fetchone()[0])


def _number(name: str) -> int:
    return int.from_bytes(blake2b(name.encode(), digest_size=8).digest(), signed=True)
