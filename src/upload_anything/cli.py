import argparse
from pathlib import Path

import qrcode
import uvicorn

from upload_anything.app import create_app
from upload_anything.config import (
    DEFAULT_MAX_UPLOAD_BYTES,
    DEFAULT_PORT,
    DEFAULT_UPLOAD_DIR,
    Settings,
)
from upload_anything.network import LOOPBACK_ADDRESS, build_url, get_lan_ip

# Listen on every network interface, otherwise only this machine could connect.
ALL_INTERFACES = "0.0.0.0"
BYTES_PER_MEBIBYTE = 1024**2


def parse_settings() -> Settings:
    parser = argparse.ArgumentParser(
        prog="upload-anything",
        description="Send files from your phone to this machine over the local network.",
    )
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--dir",
        type=Path,
        default=DEFAULT_UPLOAD_DIR,
        help="folder where received files are saved (default: ./uploads)",
    )
    parser.add_argument(
        "--max-size-mb",
        type=int,
        default=DEFAULT_MAX_UPLOAD_BYTES // BYTES_PER_MEBIBYTE,
        help="largest single file to accept, in MiB",
    )
    args = parser.parse_args()
    return Settings(
        upload_dir=args.dir.resolve(),
        port=args.port,
        max_upload_bytes=args.max_size_mb * BYTES_PER_MEBIBYTE,
    )


def print_link(url: str, settings: Settings, reachable_from_network: bool) -> None:
    print()
    print(f"  Upload Anything is running: {url}")
    print(f"  Files are saved to:        {settings.upload_dir}")
    print()
    if not reachable_from_network:
        print("  No network connection found, so this link only works on this machine.")
        print()
        return

    print("  Open the link on your phone (same network), or scan:")
    print()
    qr = qrcode.QRCode(border=2)
    qr.add_data(url)
    qr.print_ascii(invert=True)


def main() -> None:
    settings = parse_settings()
    app = create_app(settings)

    lan_ip = get_lan_ip()
    print_link(
        build_url(lan_ip, settings.port),
        settings,
        reachable_from_network=lan_ip != LOOPBACK_ADDRESS,
    )
    uvicorn.run(app, host=ALL_INTERFACES, port=settings.port, log_level="warning")
