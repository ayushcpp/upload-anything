from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from upload_anything.app import create_app
from upload_anything.config import Settings

MAX_UPLOAD_BYTES = 16


@pytest.fixture
def upload_dir(tmp_path: Path) -> Path:
    return tmp_path / "uploads"


@pytest.fixture
def client(upload_dir: Path) -> TestClient:
    settings = Settings(upload_dir=upload_dir, max_upload_bytes=MAX_UPLOAD_BYTES)
    return TestClient(create_app(settings))


def test_index_page_is_served(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Upload Anything" in response.text


def test_static_assets_are_served(client: TestClient) -> None:
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_upload_saves_the_file_and_lists_it(client: TestClient, upload_dir: Path) -> None:
    response = client.put("/api/files/hello.txt", content=b"hi there")

    assert response.status_code == 201
    assert response.json() == {"name": "hello.txt", "size": 8}
    assert (upload_dir / "hello.txt").read_bytes() == b"hi there"
    assert client.get("/api/files").json() == [{"name": "hello.txt", "size": 8}]


def test_upload_with_spaces_and_unicode_in_the_name(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.put("/api/files/my%20%E0%A4%AB%E0%A4%BC.txt", content=b"x")

    assert response.status_code == 201
    assert (upload_dir / "my फ़.txt").exists()


def test_upload_rejects_an_unusable_name(client: TestClient, upload_dir: Path) -> None:
    response = client.put("/api/files/...", content=b"data")

    assert response.status_code == 400
    assert list(upload_dir.iterdir()) == []


def test_upload_rejects_a_file_over_the_limit(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.put("/api/files/big.bin", content=b"x" * (MAX_UPLOAD_BYTES + 1))

    assert response.status_code == 413
    assert list(upload_dir.iterdir()) == []


def test_status_reports_the_limit_and_free_space(client: TestClient) -> None:
    status = client.get("/api/status").json()

    assert status["max_upload_bytes"] == MAX_UPLOAD_BYTES
    assert status["free_bytes"] > 0
    assert status["hostname"]
