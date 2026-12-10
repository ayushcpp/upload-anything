import shutil
import socket
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from upload_anything.config import Settings
from upload_anything.storage import (
    FileTooLargeError,
    InvalidFilenameError,
    list_files,
    save_stream,
)

STATIC_DIR = Path(__file__).parent / "static"


def create_app(settings: Settings) -> FastAPI:
    """Build the web app. A function (not a global) so tests can pass their own settings."""
    settings.upload_dir.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title="Upload Anything", docs_url=None, redoc_url=None)

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/status")
    def server_status() -> dict:
        return {
            "hostname": socket.gethostname(),
            "free_bytes": shutil.disk_usage(settings.upload_dir).free,
            "max_upload_bytes": settings.max_upload_bytes,
        }

    @app.get("/api/files")
    def uploaded_files() -> list[dict]:
        return [asdict(stored) for stored in list_files(settings.upload_dir)]

    @app.put("/api/files/{filename}", status_code=status.HTTP_201_CREATED)
    async def upload_file(filename: str, request: Request) -> dict:
        # The declared size lets us refuse an oversized file before receiving
        # any of it. save_stream still enforces the limit on the real data,
        # because this header can be missing or wrong.
        declared_size = request.headers.get("content-length", "")
        if declared_size.isdigit() and int(declared_size) > settings.max_upload_bytes:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE, "File is larger than the limit"
            )

        try:
            stored = await save_stream(
                request.stream(),
                settings.upload_dir,
                filename,
                settings.max_upload_bytes,
            )
        except InvalidFilenameError as error:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
        except FileTooLargeError as error:
            raise HTTPException(
                status.HTTP_413_CONTENT_TOO_LARGE, str(error)
            ) from error
        return asdict(stored)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
