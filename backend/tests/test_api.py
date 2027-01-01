import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.pb import PocketBase, get_pb


def fake_pb(user_role="user"):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/collections/users/auth-refresh":
            if request.headers.get("Authorization") == "good-user":
                return httpx.Response(200, json={"token": "good-user", "record": {"id": "u1", "email": "a@b.c", "name": "A", "role": user_role}})
            return httpx.Response(401, json={"message": "invalid"})
        return httpx.Response(404, json={"message": "not stubbed"})

    return PocketBase("http://pb.test", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


def client(role="user"):
    app = create_app()
    app.dependency_overrides[get_pb] = lambda: fake_pb(role)
    return TestClient(app)


def test_health():
    assert client().get("/api/health").json() == {"ok": True}


def test_member_routes_need_a_token():
    c = client()
    for method, path in [("get", "/api/me"), ("get", "/api/progress"), ("get", "/api/wallet"), ("get", "/api/stats"),
                         ("post", "/api/race"), ("post", "/api/wallet/buy"), ("get", "/api/admin/overview")]:
        assert getattr(c, method)(path).status_code == 401, path


def test_bad_token_is_refused():
    r = client().get("/api/me", headers={"Authorization": "Bearer nope"})
    assert r.status_code == 401


def test_admin_routes_refuse_members():
    r = client("user").get("/api/admin/overview", headers={"Authorization": "Bearer good-user"})
    assert r.status_code == 403


def test_buy_rejects_unknown_plan_before_touching_money():
    # The body is validated before the handler runs, so no wallet code is reached.
    r = client().post("/api/wallet/buy", json={"plan": "x"}, headers={"Authorization": "Bearer good-user"})
    assert r.status_code == 422


def test_pocketbase_login_rejected_path_is_401_not_500():
    r = client().get("/api/progress", headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401
