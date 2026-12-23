from fastapi.testclient import TestClient
from main import app, _validate_source_url
from fastapi import HTTPException
import pytest

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_music_search_requires_query():
    response = client.get("/api/music/search")
    assert response.status_code == 422

def test_music_search_rejects_empty_query():
    response = client.get("/api/music/search?q=%20%20")
    assert response.status_code in (400, 503, 502)

def test_release_id_validation(monkeypatch):
    response = client.get("/api/music/release/not-an-id")
    assert response.status_code == 400

def test_resolver_rejects_http():
    with pytest.raises(HTTPException):
        _validate_source_url("http://youtube.com/watch?v=test")

def test_resolver_rejects_unknown_host():
    with pytest.raises(HTTPException):
        _validate_source_url("https://example.com/audio.mp3")

def test_resolver_rejects_private_ip(monkeypatch):
    import main
    monkeypatch.setattr(main.socket, "getaddrinfo", lambda *a, **k: [(None,None,None,None,("127.0.0.1",443))])
    with pytest.raises(HTTPException):
        _validate_source_url("https://youtube.com/watch?v=test")
