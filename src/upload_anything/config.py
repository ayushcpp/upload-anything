from dataclasses import dataclass
from pathlib import Path

DEFAULT_PORT = 8000
DEFAULT_UPLOAD_DIR = Path("uploads")
DEFAULT_MAX_UPLOAD_BYTES = 4 * 1024**3


@dataclass(frozen=True)
class Settings:
    """Everything the server needs to know, decided once at startup."""

    upload_dir: Path = DEFAULT_UPLOAD_DIR
    port: int = DEFAULT_PORT
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES
