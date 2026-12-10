# Upload Anything

Send files from your phone to a computer over the local network.

Run one command on the computer. It prints a link and a QR code. Open the link
on your phone, choose files, and they are saved into a folder on the computer.

## Requirements

- [uv](https://docs.astral.sh/uv/) and `git`. uv downloads the right Python
  version by itself.
- The phone and the computer must be on the same network (same router).

Install uv on Linux:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Run

```sh
git clone https://github.com/ayushcpp/upload-anything.git
cd upload-anything
uv run upload-anything
```

The first run installs the dependencies. Then open the printed link on your
phone, or scan the QR code. Stop the server with `Ctrl+C`.

Received files go to `uploads/` inside the project folder.

### Options

| Option          | Default     | Meaning                                |
| --------------- | ----------- | -------------------------------------- |
| `--port`        | `8000`      | Port the server listens on             |
| `--dir`         | `./uploads` | Folder where received files are saved  |
| `--max-size-mb` | `4096`      | Largest single file to accept, in MiB  |

Example:

```sh
uv run upload-anything --port 9000 --dir ~/phone-files
```

## If the phone cannot open the link

- Check that both devices are on the same router.
- A firewall on the computer may be blocking the port. Allow incoming TCP on
  the port you chose (8000 by default).
- Some guest or public Wi-Fi networks stop devices from talking to each other.

## How it works

| File                               | Job                                               |
| ---------------------------------- | ------------------------------------------------- |
| `src/upload_anything/cli.py`       | Reads the options, prints the link, starts the server |
| `src/upload_anything/config.py`    | Settings and their defaults                       |
| `src/upload_anything/network.py`   | Finds the computer's address on the local network |
| `src/upload_anything/storage.py`   | Makes file names safe and writes uploads to disk  |
| `src/upload_anything/app.py`       | The web routes                                    |
| `src/upload_anything/static/`      | The page the phone opens                          |

Uploads are written in small chunks to a temporary file and renamed when
complete, so large files do not fill memory and a dropped connection never
leaves a half-written file. An existing file is never overwritten: a second
`photo.jpg` is saved as `photo (1).jpg`.

There is no login. Anyone on the same network who has the link can upload, so
run it only on a network you trust.

## Tests

```sh
uv run pytest
```
