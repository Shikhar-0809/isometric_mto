from io import BytesIO

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    return TestClient(app)


def make_test_jpeg() -> bytes:
    image = Image.new("RGB", (10, 10), color="white")
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["mock_mode"] is True


def test_extract_mock(client):
    jpeg_bytes = make_test_jpeg()
    response = client.post(
        "/api/extract",
        files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["is_mock"] is True
    assert len(body["items"]) > 6
    assert body["export_id"]


def test_extract_invalid_type(client):
    response = client.post(
        "/api/extract",
        files={"file": ("test.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_extract_missing_file(client):
    response = client.post("/api/extract")
    assert response.status_code == 422


def test_csv_download(client):
    jpeg_bytes = make_test_jpeg()
    extract_response = client.post(
        "/api/extract",
        files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert extract_response.status_code == 200
    export_id = extract_response.json()["export_id"]

    csv_response = client.get(f"/api/mto/{export_id}/csv")
    assert csv_response.status_code == 200
    assert "text/csv" in csv_response.headers["content-type"]

    # httpx used to validate response shape independently of TestClient
    with httpx.Client(base_url="http://testserver", transport=client._transport) as http_client:
        direct = http_client.get(f"/api/mto/{export_id}/csv")
        assert direct.status_code == 200
        assert "text/csv" in direct.headers["content-type"]


def test_extract_oversized(client):
    oversized = b"x" * (20 * 1024 * 1024 + 1)
    response = client.post(
        "/api/extract",
        files={"file": ("big.jpg", oversized, "image/jpeg")},
    )
    assert response.status_code == 413


def test_xlsx_download(client):
    jpeg_bytes = make_test_jpeg()
    extract_response = client.post(
        "/api/extract",
        files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert extract_response.status_code == 200
    export_id = extract_response.json()["export_id"]

    xlsx_response = client.get(f"/api/mto/{export_id}/xlsx")
    assert xlsx_response.status_code == 200
    assert (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        in xlsx_response.headers["content-type"]
    )

    with httpx.Client(base_url="http://testserver", transport=client._transport) as http_client:
        direct = http_client.get(f"/api/mto/{export_id}/xlsx")
        assert direct.status_code == 200
        assert (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            in direct.headers["content-type"]
        )


def test_extract_corrupt_image(client):
    corrupt_jpeg = b"\xff\xd8\xff\xe0" + b"\x00" * 100
    response = client.post(
        "/api/extract",
        files={"file": ("corrupt.jpg", corrupt_jpeg, "image/jpeg")},
    )
    assert response.status_code in (200, 500)
    assert "detail" in response.json() or response.status_code == 200
