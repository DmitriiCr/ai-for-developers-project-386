from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

INDEX_HTML = "<!doctype html><title>Календарь звонков</title>"
ASSET_JS = "console.log('app')"
FAVICON_SVG = "<svg/>"


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "index-abc123.js").write_text(ASSET_JS, encoding="utf-8")
    (tmp_path / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    return TestClient(create_app(tmp_path))


@pytest.mark.parametrize("path", ["/", "/book"])
def test_page_paths_serve_index_html(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.text == INDEX_HTML


@pytest.mark.parametrize(
    ("path", "body"), [("/assets/index-abc123.js", ASSET_JS), ("/favicon.svg", FAVICON_SVG)]
)
def test_build_file_is_served_as_is(client: TestClient, path: str, body: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert response.text == body


def test_missing_asset_is_404_not_index_html(client: TestClient) -> None:
    response = client.get("/assets/nope.js")

    assert response.status_code == 404
    assert response.text != INDEX_HTML


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_unknown_api_path_is_json_404(client: TestClient, method: str) -> None:
    response = client.request(method, "/api/nope")

    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_api_still_answers_next_to_frontend(client: TestClient) -> None:
    response = client.get("/api/event-types")

    assert response.status_code == 200
    assert response.json() == []


def test_missing_build_folder_serves_api_only(tmp_path: Path) -> None:
    client = TestClient(create_app(tmp_path / "missing"))

    assert client.get("/api/event-types").json() == []
    assert client.get("/").status_code == 404
