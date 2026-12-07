from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

from app.config import Settings
from app.main import create_app


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session", autouse=True)
def migrations(settings: Settings):
    if make_url(settings.database_url).database != "reelrank_test":
        pytest.fail("Run integration tests against a disposable reelrank_test database")
    config = Config("alembic.ini")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    command.check(config)
    try:
        yield
    finally:
        command.downgrade(config, "base")


@pytest.fixture
def client(settings: Settings):
    with TestClient(
        create_app(settings),
        base_url=settings.browser_origin,
        headers={"Origin": settings.browser_origin},
        client=(token_urlsafe(8), 5000),
    ) as browser:
        yield browser


def credentials() -> dict[str, str]:
    return {
        "email": f"{token_urlsafe(12)}@example.com",
        "display_name": "Avery",
        "password": token_urlsafe(22),
    }


def bearer(response) -> dict[str, str]:
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_readiness_and_catalog_seed(client: TestClient):
    assert client.get("/api/health/live").status_code == 200
    assert client.get("/api/health/ready").status_code == 200
    interests = client.get("/api/v1/interests").json()
    assert len(interests) == 9
    assert {"slug": "programming", "label": "Programming"} in interests


def test_account_lifecycle(client: TestClient):
    data = credentials()
    registration = client.post("/api/v1/auth/register", json=data)
    assert registration.status_code == 201
    assert "HttpOnly" in registration.headers["set-cookie"]
    assert "SameSite=strict" in registration.headers["set-cookie"]
    if client.base_url.scheme == "https":
        assert "Secure" in registration.headers["set-cookie"]
    assert registration.headers["cache-control"] == "no-store"
    original_cookie = client.cookies["reelrank_refresh"]

    auth = bearer(registration)
    me = client.get("/api/v1/me", headers=auth)
    assert me.status_code == 200
    assert me.json()["email"] == data["email"].casefold()
    assert me.json()["interests"] == []
    updated = client.put(
        "/api/v1/me",
        headers=auth,
        json={"display_name": "Avery Lee", "interests": ["travel", "ai", "travel"]},
    )
    assert updated.status_code == 200
    assert updated.json()["interests"] == ["ai", "travel"]
    assert (
        client.put(
            "/api/v1/me",
            headers=auth,
            json={"display_name": "Discard this", "interests": ["unknown"]},
        ).status_code
        == 422
    )
    assert client.get("/api/v1/me", headers=auth).json() == updated.json()

    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    assert client.cookies["reelrank_refresh"] != original_cookie
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={"Cookie": f"reelrank_refresh={original_cookie}"},
        ).status_code
        == 401
    )
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert "reelrank_refresh" not in client.cookies
    assert client.get("/api/v1/me", headers=bearer(refreshed)).status_code == 401

    assert (
        client.post("/api/v1/auth/login", json={**data, "password": "incorrect"}).status_code == 401
    )
    logged_in = client.post("/api/v1/auth/login", json=data)
    assert logged_in.status_code == 200
    assert client.get("/api/v1/me", headers=bearer(logged_in)).json() == updated.json()
    assert (
        client.post(
            "/api/v1/auth/register",
            json={
                **data,
                "email": data["email"].upper(),
            },
        ).status_code
        == 409
    )


def test_origin_validation_and_password_redaction(client: TestClient):
    data = credentials()
    assert (
        client.post(
            "/api/v1/auth/register", json=data, headers={"Origin": "https://example.com"}
        ).status_code
        == 403
    )
    invalid = client.post("/api/v1/auth/register", json={**data, "password": "secret!"})
    assert invalid.status_code == 422
    assert "secret!" not in invalid.text
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_refresh_rotates_once_under_concurrency(client: TestClient):
    assert client.post("/api/v1/auth/register", json=credentials()).status_code == 201
    cookie = client.cookies["reelrank_refresh"]

    def refresh() -> int:
        return client.post(
            "/api/v1/auth/refresh",
            headers={
                "Cookie": f"reelrank_refresh={cookie}",
            },
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(lambda _: refresh(), range(2)))
    assert sorted(statuses) == [200, 401]


def test_rate_limit(settings: Settings):
    limited = settings.model_copy(update={"auth_requests_per_minute": 2})
    with TestClient(
        create_app(limited),
        headers={"Origin": settings.browser_origin},
        client=(token_urlsafe(8), 5000),
    ) as browser:
        for _ in range(2):
            assert browser.post("/api/v1/auth/refresh").status_code == 401
        response = browser.post("/api/v1/auth/refresh")
        assert response.status_code == 429
        assert response.headers["retry-after"] == "60"


def test_feedback_ranking_and_isolation(client: TestClient):
    path = "/api/v1/feeds/personal"
    a = bearer(client.post("/api/v1/auth/register", json=credentials()))
    b = bearer(client.post("/api/v1/auth/register", json=credentials()))
    baseline = client.get(path, headers=a).json()
    items = baseline["recommendations"]
    assert 30 <= len({item["id"] for item in items}) == len(items) <= 50
    first = items[0]
    endpoint = path + "/feedback/" + first["id"]

    def act(action):
        response = client.put(endpoint, headers=a, json={"action": action})
        assert response.status_code == 200
        return response.json()

    saved = act("save")
    assert saved == act("save")
    assert all(item["id"] != first["id"] for item in saved["recommendations"])
    best = saved["recommendations"][0]
    assert best["score"] == 3 * len(set(first["topics"]) & set(best["topics"])) > 0
    assert client.get(path, headers=b).json() == baseline
    assert client.get("/api/v1/feeds/comparison", headers=a).json() == baseline
    skipped = act("skip")
    assert skipped["recommendations"][-1]["score"] < 0
    assert client.get(path, headers=a).json() == skipped
    assert act(None) == baseline
