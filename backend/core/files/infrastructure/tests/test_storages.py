"""One set of tests for every adapter of the port `FileStorage`."""

import sys
from collections.abc import Iterable, Iterator
from errno import ENOSPC
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Self

import pytest

from core.files.application.ports import FileStorage, MissingContentError
from core.files.infrastructure import local_storage
from core.files.infrastructure.local_storage import InvalidStorageKeyError, LocalStorage
from tests.fakes import MemoryStorage

KEY = "ab" * 32


@pytest.fixture(params=["local", "memory"])
def storage(request: pytest.FixtureRequest, tmp_path: Path) -> FileStorage:
    return LocalStorage(tmp_path / "files") if request.param == "local" else MemoryStorage({})


def test_content_comes_back_as_it_was(storage: FileStorage) -> None:
    storage.save(KEY, [b"one ", b"two"])

    with storage.open(KEY) as content:
        assert content.read() == b"one two"


def test_saving_the_same_content_again_is_harmless(storage: FileStorage) -> None:
    storage.save(KEY, [b"one"])
    storage.save(KEY, [b"one"])

    with storage.open(KEY) as content:
        assert content.read() == b"one"


def test_missing_content_has_its_own_error(storage: FileStorage) -> None:
    with pytest.raises(MissingContentError):
        storage.open(KEY)


def test_interrupted_saving_leaves_no_half_of_a_file(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)

    def broken() -> Iterator[bytes]:
        yield b"half"
        raise ConnectionError

    with pytest.raises(ConnectionError):
        storage.save(KEY, broken())
    with pytest.raises(MissingContentError):
        storage.open(KEY)

    assert [path for path in tmp_path.rglob("*") if path.is_file()] == []


class FullDisk:
    """A file that fails when written down and fails again when closed, as on a full disk."""

    def __init__(self, folder: Path) -> None:
        self._real = NamedTemporaryFile(dir=folder, delete=False)  # noqa: SIM115 why: closed in __exit__
        self.name = self._real.name

    def __enter__(self) -> Self:
        return self

    def writelines(self, _chunks: Iterable[bytes]) -> None:
        raise OSError(ENOSPC, "full")

    def close(self) -> None:
        self._real.close()
        raise OSError(ENOSPC, "full")

    def __exit__(self, *_error: object) -> None:
        self.close()


def test_full_disk_is_not_filled_with_drafts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def full(**options: Any) -> FullDisk:
        return FullDisk(options["dir"])

    monkeypatch.setattr(local_storage, "NamedTemporaryFile", full)

    with pytest.raises(OSError, match="full"):
        LocalStorage(tmp_path).save(KEY, [b"x"])

    assert [path for path in tmp_path.rglob("*") if path.is_file()] == []


def test_two_people_save_the_same_content_at_once(tmp_path: Path) -> None:
    """The first one is done, and somebody already reads it, before the second one ends."""
    storage = LocalStorage(tmp_path)
    readers = []

    def slow() -> Iterator[bytes]:
        yield b"one "
        storage.save(KEY, [b"one two"])
        readers.append(storage.open(KEY))
        yield b"two"

    storage.save(KEY, slow())

    with readers[0] as earlier, storage.open(KEY) as later:
        assert (earlier.read(), later.read()) == (b"one two", b"one two")
    assert len([path for path in tmp_path.rglob("*") if path.is_file()]) == 1


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has other rights to folders")
def test_other_accounts_of_the_server_see_nothing(tmp_path: Path) -> None:
    LocalStorage(tmp_path / "files").save(KEY, [b"x"])

    modes = {path.stat().st_mode & 0o077 for path in (tmp_path / "files").rglob("*")}
    assert modes | {(tmp_path / "files").stat().st_mode & 0o077} == {0}


@pytest.mark.parametrize("key", ["", "../../etc/passwd", "AB" * 32, "ab" * 31, f"{KEY}/x"])
def test_key_cannot_lead_out_of_the_folder(tmp_path: Path, key: str) -> None:
    storage = LocalStorage(tmp_path)

    with pytest.raises(InvalidStorageKeyError):
        storage.save(key, [b"x"])
    with pytest.raises(InvalidStorageKeyError):
        storage.open(key)
