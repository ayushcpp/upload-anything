import os
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from pathlib import Path

MAX_FILENAME_BYTES = 200
_TEMP_SUFFIX = ".part"


class UploadError(Exception):
    """Base class for problems caused by the upload itself, not by the server."""


class InvalidFilenameError(UploadError):
    pass


class FileTooLargeError(UploadError):
    pass


@dataclass(frozen=True)
class StoredFile:
    name: str
    size: int


def sanitize_filename(raw_name: str) -> str:
    """Turn a name sent by the client into one that is safe to create on disk.

    The client controls this string, so it must never be able to point
    outside the upload folder (for example "../../.bashrc").
    """
    last_component = raw_name.replace("\\", "/").rsplit("/", 1)[-1]
    printable = "".join(char for char in last_component if char.isprintable())
    # Leading dots are dropped so uploads can never be hidden files or
    # collide with the temporary files written during an upload.
    name = printable.strip().lstrip(".").strip()

    if not name:
        raise InvalidFilenameError(f"Not a usable file name: {raw_name!r}")
    if len(name.encode("utf-8")) > MAX_FILENAME_BYTES:
        raise InvalidFilenameError("File name is too long")
    return name


def pick_free_path(directory: Path, name: str) -> Path:
    """Return a path in `directory` that does not exist yet.

    "photo.jpg" becomes "photo (1).jpg", "photo (2).jpg", ... so an upload
    never overwrites a file that is already there.
    """
    candidate = directory / name
    stem, suffix = candidate.stem, candidate.suffix
    counter = 1
    while candidate.exists():
        candidate = directory / f"{stem} ({counter}){suffix}"
        counter += 1
    return candidate


async def save_stream(
    chunks: AsyncIterator[bytes],
    directory: Path,
    raw_name: str,
    max_bytes: int,
) -> StoredFile:
    """Write an incoming upload to disk chunk by chunk.

    The data goes to a temporary file first and is renamed only once it is
    complete, so a dropped connection never leaves a half-written file that
    looks like a finished upload.
    """
    name = sanitize_filename(raw_name)
    temp_path = directory / f".{uuid.uuid4().hex}{_TEMP_SUFFIX}"
    size = 0

    try:
        # Plain blocking writes are fine here: chunks are small and this
        # server is used by one person at a time.
        with temp_path.open("wb") as temp_file:
            async for chunk in chunks:
                size += len(chunk)
                if size > max_bytes:
                    raise FileTooLargeError(
                        f"File is larger than the {max_bytes} byte limit"
                    )
                temp_file.write(chunk)

        final_path = pick_free_path(directory, name)
        os.replace(temp_path, final_path)
    except BaseException:
        # BaseException on purpose: a cancelled request (client disconnect)
        # must clean up its partial file too.
        temp_path.unlink(missing_ok=True)
        raise

    return StoredFile(name=final_path.name, size=size)


def list_files(directory: Path) -> list[StoredFile]:
    """Return finished uploads, newest first."""
    finished = [
        path
        for path in directory.iterdir()
        if path.is_file() and not path.name.startswith(".")
    ]
    finished.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return [StoredFile(name=path.name, size=path.stat().st_size) for path in finished]
