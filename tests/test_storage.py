import asyncio
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from upload_anything.storage import (
    FileTooLargeError,
    InvalidFilenameError,
    list_files,
    pick_free_path,
    sanitize_filename,
    save_stream,
)


async def as_stream(*chunks: bytes) -> AsyncIterator[bytes]:
    for chunk in chunks:
        yield chunk


@pytest.mark.parametrize(
    ("raw_name", "expected"),
    [
        ("photo.jpg", "photo.jpg"),
        ("../../etc/passwd", "passwd"),
        ("C:\\Users\\me\\notes.txt", "notes.txt"),
        (".bashrc", "bashrc"),
        ("  holiday video.mp4  ", "holiday video.mp4"),
        ("report\x00.pdf", "report.pdf"),
        ("फ़ोटो.png", "फ़ोटो.png"),
    ],
)
def test_sanitize_filename_keeps_only_a_safe_name(raw_name: str, expected: str) -> None:
    assert sanitize_filename(raw_name) == expected


@pytest.mark.parametrize("raw_name", ["", "..", "...", "folder/", " ", "a" * 300])
def test_sanitize_filename_rejects_unusable_names(raw_name: str) -> None:
    with pytest.raises(InvalidFilenameError):
        sanitize_filename(raw_name)


def test_pick_free_path_numbers_duplicates(tmp_path: Path) -> None:
    (tmp_path / "photo.jpg").touch()
    (tmp_path / "photo (1).jpg").touch()

    assert pick_free_path(tmp_path, "photo.jpg") == tmp_path / "photo (2).jpg"
    assert pick_free_path(tmp_path, "other.jpg") == tmp_path / "other.jpg"


def test_save_stream_writes_all_chunks(tmp_path: Path) -> None:
    stored = asyncio.run(
        save_stream(as_stream(b"hello ", b"world"), tmp_path, "greeting.txt", 100)
    )

    assert stored.name == "greeting.txt"
    assert stored.size == 11
    assert (tmp_path / "greeting.txt").read_bytes() == b"hello world"


def test_save_stream_never_overwrites(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_bytes(b"original")

    stored = asyncio.run(save_stream(as_stream(b"new"), tmp_path, "notes.txt", 100))

    assert stored.name == "notes (1).txt"
    assert (tmp_path / "notes.txt").read_bytes() == b"original"


def test_save_stream_removes_partial_file_when_too_large(tmp_path: Path) -> None:
    with pytest.raises(FileTooLargeError):
        asyncio.run(save_stream(as_stream(b"12345", b"67890"), tmp_path, "big.bin", 8))

    assert list(tmp_path.iterdir()) == []


def test_list_files_hides_unfinished_uploads(tmp_path: Path) -> None:
    (tmp_path / "done.txt").write_bytes(b"abc")
    (tmp_path / ".1234.part").write_bytes(b"half")

    listed = list_files(tmp_path)

    assert [(stored.name, stored.size) for stored in listed] == [("done.txt", 3)]
