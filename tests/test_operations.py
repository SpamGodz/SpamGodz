from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz() -> None:
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_process_doc_normalizes_and_counts() -> None:
    resp = client.post(
        "/operations:process-doc",
        json={"document": "  hello   world\n\nfoo  "},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["kind"] == "operations.process_doc"
    assert body["normalized_document"] == "hello world foo"
    assert body["stats"]["words"] == 3
    assert body["stats"]["characters"] == len("hello world foo")
    assert body["stats"]["lines"] == 1
    assert len(body["stats"]["sha256"]) == 64


def test_process_doc_preserves_when_normalization_disabled() -> None:
    resp = client.post(
        "/operations:process-doc",
        json={
            "document": "line one\nline two\nline three",
            "normalize_whitespace": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["normalized_document"] == "line one\nline two\nline three"
    assert body["stats"]["lines"] == 3
    assert body["stats"]["words"] == 6


def test_process_doc_requires_document() -> None:
    resp = client.post("/operations:process-doc", json={})
    assert resp.status_code == 422
