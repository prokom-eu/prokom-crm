"""Names that must differ between worktrees, so parallel sessions do not share a test database."""

import hashlib
import re
from pathlib import Path

# PostgreSQL cuts names at 63 characters; the rest is "test_", "_", the hash and xdist's "_gw99".
MAX_SLUG_LENGTH = 40
HASH_LENGTH = 8


def database_name(worktree: Path) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", worktree.name.lower()).strip("_")[:MAX_SLUG_LENGTH]
    # why: two clones may have the same directory name; the full path tells them apart.
    path_hash = hashlib.sha256(worktree.as_posix().encode()).hexdigest()[:HASH_LENGTH]
    return f"test_{slug}_{path_hash}"
