"""One set of tests for every adapter of the port `FileStorage`."""

from pathlib import Path

import pytest

from core.files.application.ports import FileStorage, MissingContentError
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


def test_saving_again_changes_nothing(storage: FileStorage) -> None:
    storage.save(KEY, [b"one"])
    storage.save(KEY, [b"one"])

    with storage.open(KEY) as content:
        assert content.read() == b"one"


def test_missing_content_has_its_own_error(storage: FileStorage) -> None:
    with pytest.raises(MissingContentError):
        storage.open(KEY)


def test_interrupted_saving_leaves_no_half_of_a_file(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)

    def broken() -> object:
        yield b"half"
        raise ConnectionError

    with pytest.raises(ConnectionError):
        storage.save(KEY, broken())  # type: ignore[arg-type]  # why: a generator that breaks
    with pytest.raises(MissingContentError):
        storage.open(KEY)

    assert [path for path in tmp_path.rglob("*") if path.is_file()] == []


@pytest.mark.parametrize("key", ["", "../../etc/passwd", "AB" * 32, "ab" * 31, f"{KEY}/x"])
def test_key_cannot_lead_out_of_the_folder(tmp_path: Path, key: str) -> None:
    storage = LocalStorage(tmp_path)

    with pytest.raises(InvalidStorageKeyError):
        storage.save(key, [b"x"])
    with pytest.raises(InvalidStorageKeyError):
        storage.open(key)
