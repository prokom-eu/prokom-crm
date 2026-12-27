from pathlib import Path

from config.worktree import database_name

POSTGRES_NAME_LIMIT = 63
XDIST_SUFFIX = "_gw99"


def test_database_name_contains_the_worktree_directory() -> None:
    name = database_name(Path("/repo/worktrees/krok-1.4-Sprawy"))

    assert name.startswith("test_krok_1_4_sprawy_")


def test_worktrees_with_the_same_directory_name_get_different_databases() -> None:
    first = database_name(Path("/a/prokom-crm"))
    second = database_name(Path("/b/prokom-crm"))

    assert first != second


def test_database_name_is_stable_for_one_worktree() -> None:
    path = Path("/a/prokom-crm")

    assert database_name(path) == database_name(path)


def test_long_directory_name_leaves_room_for_the_xdist_suffix() -> None:
    name = database_name(Path("/repo") / ("very-long-worktree-name-" * 5))

    assert len(name + XDIST_SUFFIX) <= POSTGRES_NAME_LIMIT
