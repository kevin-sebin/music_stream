import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.db.database import get_db
from backend.models.users import users
from backend.routers.auth import router
from backend.services import password_auth_service


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    users.__table__.create(engine)

    def override_get_db():
        with Session(engine) as session:
            yield session

    app = FastAPI()
    app.include_router(router)
    app.state.test_engine = engine
    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(
        password_auth_service,
        "create_access_token",
        lambda user_id: f"test-token-{user_id}",
    )

    with TestClient(app) as test_client:
        yield test_client

    engine.dispose()


def test_register_and_login_use_hashed_password_and_issue_tokens(client):
    registration = client.post(
        "/auth/register",
        json={
            "email": "Listener@Example.com",
            "password": "StrongPassword123!",
        },
    )

    assert registration.status_code == 201
    registered_user = registration.json()["user"]
    assert registration.json()["access_token"] == "test-token-1"
    assert registered_user["email"] == "listener@example.com"
    assert registered_user["name"] == "listener"
    assert "password_hash" not in registration.json()
    with Session(client.app.state.test_engine) as session:
        stored_user = session.query(users).filter_by(email=registered_user["email"]).one()
        assert stored_user.password_hash != "StrongPassword123!"
        assert stored_user.password_hash.startswith("$argon2id$")

    login = client.post(
        "/auth/login",
        json={
            "email": "listener@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert login.status_code == 200
    assert login.json()["access_token"] == "test-token-1"
    assert login.json()["user"] == registered_user


def test_registration_rejects_duplicate_email_and_short_password(client):
    payload = {
        "email": "listener@example.com",
        "password": "StrongPassword123!",
    }
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409
    assert (
        client.post(
            "/auth/register",
            json={"email": "other@example.com", "password": "short"},
        ).status_code
        == 422
    )


def test_login_uses_same_error_for_unknown_email_and_wrong_password(client):
    client.post(
        "/auth/register",
        json={
            "email": "listener@example.com",
            "password": "StrongPassword123!",
        },
    )

    wrong_password = client.post(
        "/auth/login",
        json={"email": "listener@example.com", "password": "WrongPassword123!"},
    )
    unknown_email = client.post(
        "/auth/login",
        json={"email": "unknown@example.com", "password": "WrongPassword123!"},
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_google_only_account_cannot_register_or_login_with_password(client):
    with Session(client.app.state.test_engine) as session:
        session.add(
            users(
                google_id="google-user-1",
                email="google@example.com",
                name="Google user",
            )
        )
        session.commit()

    payload = {"email": "google@example.com", "password": "StrongPassword123!"}
    assert client.post("/auth/register", json=payload).status_code == 409
    response = client.post("/auth/login", json=payload)

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."
