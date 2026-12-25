import os

os.environ["DATABASE_URL"] = "sqlite:////tmp/jobagent_test.db"
os.environ["SECRET_KEY"] = "test-secret-key"

import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)

USER = {"email": "jane@example.com", "password": "secret123", "full_name": "Jane Doe"}


@pytest.fixture(autouse=True)
def clean_db():
    from backend.database.session import engine
    from backend.models.base import Base

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def register_user():
    return client.post("/auth/register", json=USER)


def login_user():
    return client.post(
        "/auth/login", data={"username": USER["email"], "password": USER["password"]}
    )


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_register_user():
    response = register_user()
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == USER["email"]
    assert body["full_name"] == USER["full_name"]
    assert body["is_active"] is True
    assert "hashed_password" not in body
    assert "password" not in body


def test_register_duplicate_email_fails():
    assert register_user().status_code == 201
    response = register_user()
    assert response.status_code == 400


def test_login_success_returns_token():
    register_user()
    response = login_user()
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_wrong_password_fails():
    register_user()
    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": "wrongpass"}
    )
    assert response.status_code == 401


def test_login_unknown_user_fails():
    response = client.post(
        "/auth/login", data={"username": "nobody@example.com", "password": "x"}
    )
    assert response.status_code == 401


def test_me_requires_authentication():
    response = client.get("/users/me")
    assert response.status_code == 401


def test_me_with_invalid_token_fails():
    response = client.get(
        "/users/me", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


def test_me_returns_current_user():
    register_user()
    token = login_user().json()["access_token"]
    response = client.get(
        "/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["email"] == USER["email"]


def test_update_full_name():
    register_user()
    token = login_user().json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    response = client.patch("/users/me", json={"full_name": "Janet Doe"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Janet Doe"
    me = client.get("/users/me", headers=headers)
    assert me.json()["full_name"] == "Janet Doe"
