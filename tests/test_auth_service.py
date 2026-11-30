import asyncio

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.services import auth_service


def make_request(accept, query_string=b""):
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/auth/google/login",
            "raw_path": b"/auth/google/login",
            "query_string": query_string,
            "headers": [
                (b"accept", accept.encode()),
                (b"referer", b"http://127.0.0.1:8199/"),
            ],
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 8000),
            "session": {},
        }
    )


def test_google_login_uses_only_configured_frontend_redirect(monkeypatch):
    observed = {}

    class GoogleClient:
        async def authorize_redirect(self, request, redirect_uri):
            observed["redirect_uri"] = redirect_uri

    class OAuth:
        google = GoogleClient()

    monkeypatch.setattr(auth_service, "oauth", OAuth())
    monkeypatch.setattr(auth_service, "GOOGLE_OAUTH_ENABLED", True)
    monkeypatch.setattr(
        auth_service, "GOOGLE_REDIRECT_URI", "https://accounts.example/callback"
    )
    monkeypatch.setattr(
        auth_service, "DEFAULT_FRONTEND_URL", "https://music.example"
    )
    request = make_request(
        "text/html",
        b"next=http%3A%2F%2F127.0.0.1%3A8199",
    )

    asyncio.run(auth_service.google_login(request))

    assert request.session["frontend_redirect"] == "https://music.example"
    assert observed["redirect_uri"] == "https://accounts.example/callback"


def test_google_login_keeps_json_requests_out_of_frontend_redirect_flow(monkeypatch):
    class GoogleClient:
        async def authorize_redirect(self, request, redirect_uri):
            return None

    class OAuth:
        google = GoogleClient()

    monkeypatch.setattr(auth_service, "oauth", OAuth())
    monkeypatch.setattr(auth_service, "GOOGLE_OAUTH_ENABLED", True)
    monkeypatch.setattr(
        auth_service, "GOOGLE_REDIRECT_URI", "https://accounts.example/callback"
    )
    request = make_request(
        "application/json",
        b"next=http%3A%2F%2F127.0.0.1%3A8199",
    )

    asyncio.run(auth_service.google_login(request))

    assert "frontend_redirect" not in request.session


def test_google_login_returns_service_unavailable_when_not_configured(monkeypatch):
    monkeypatch.setattr(auth_service, "GOOGLE_OAUTH_ENABLED", False)
    request = make_request("text/html")

    with pytest.raises(HTTPException) as error:
        asyncio.run(auth_service.google_login(request))

    assert error.value.status_code == 503
