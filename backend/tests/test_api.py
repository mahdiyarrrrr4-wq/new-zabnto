import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.pb import PocketBase, get_pb


def fake_pb(handler) -> PocketBase:
    transport = httpx.MockTransport(handler)
    return PocketBase("http://pb.test", client=httpx.AsyncClient(transport=transport))


@pytest.fixture
def client():
    return TestClient(create_app())


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_languages_lists_seven(client):
    r = client.get("/api/languages")
    assert r.status_code == 200
    assert [x["code"] for x in r.json()] == ["de", "en", "tr", "fr", "es", "ru", "ar"]


def test_topics_rejects_unknown_language(client):
    r = client.get("/api/topics", params={"lang": "xx"})
    assert r.status_code == 422


def test_progress_requires_login(client):
    r = client.get("/api/progress")
    assert r.status_code == 401


def test_wallet_requires_login(client):
    r = client.get("/api/wallet")
    assert r.status_code == 401


def test_topics_returns_ordered_records():
    def handler(request: httpx.Request) -> httpx.Response:
        assert "topics/records" in request.url.path
        assert 'lang = "de"' in request.url.params["filter"]
        return httpx.Response(
            200,
            json={
                "page": 1,
                "totalPages": 1,
                "items": [
                    {"id": "t1", "title": "سلام", "level": "A1", "position": 0},
                    {"id": "t2", "title": "اعداد", "level": "A1", "position": 1},
                ],
            },
        )

    app = create_app()
    app.dependency_overrides[get_pb] = lambda: fake_pb(handler)
    client = TestClient(app)
    r = client.get("/api/topics", params={"lang": "de"})
    assert r.status_code == 200
    assert [t["id"] for t in r.json()] == ["t1", "t2"]
