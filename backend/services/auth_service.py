import os
from urllib.parse import quote
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from backend.core.oauth import oauth
from backend.core.config import GOOGLE_OAUTH_ENABLED, GOOGLE_REDIRECT_URI
from backend.models.users import users
from backend.services.jwt_service import create_access_token


DEFAULT_FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")


def _configured_google_redirect_uri() -> str:
    if not GOOGLE_OAUTH_ENABLED or not GOOGLE_REDIRECT_URI:
        raise HTTPException(
            status_code=503,
            detail="Google sign-in is not configured.",
        )
    return GOOGLE_REDIRECT_URI


async def google_login(request: Request):
    redirect_uri = _configured_google_redirect_uri()
    if "text/html" in request.headers.get("accept", ""):
        request.session["frontend_redirect"] = DEFAULT_FRONTEND_URL

    return await oauth.google.authorize_redirect(
        request,
        redirect_uri
    )


async def google_callback(request: Request, db: Session):
    _configured_google_redirect_uri()
    frontend_redirect = request.session.pop("frontend_redirect", None)
    if not frontend_redirect and "text/html" in request.headers.get("accept", "") and request.query_params.get("format") != "json":
        frontend_redirect = DEFAULT_FRONTEND_URL

    oauth_error = request.query_params.get("error")
    if oauth_error:
        error_desc = request.query_params.get("error_description") or oauth_error
        if frontend_redirect:
            return RedirectResponse(
                url=f"{frontend_redirect}/#auth_error={quote(error_desc)}",
                status_code=302,
            )
        raise HTTPException(status_code=400, detail=error_desc)

    try:
        token = await oauth.google.authorize_access_token(request)
        user_info = token.get('userinfo')

        if not user_info or not user_info.get('email_verified'):
            raise ValueError('Google account email is not verified')
        google_id = user_info['sub']

        user = db.query(users).filter(users.google_id == google_id).first()
        if not user:
            user = users(
                google_id=google_id,
                email=user_info['email'],
                name=user_info['name'],
                picture=user_info.get('picture'),
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            updated = False
            if user_info.get('picture') and user.picture != user_info.get('picture'):
                user.picture = user_info.get('picture')
                updated = True
            if user_info.get('name') and user.name != user_info.get('name'):
                user.name = user_info.get('name')
                updated = True
            if updated:
                db.commit()
                db.refresh(user)

        access_token = create_access_token(user.uid)

        if frontend_redirect:
            return RedirectResponse(
                url=f"{frontend_redirect}/#access_token={quote(access_token, safe='')}",
                status_code=302,
            )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user.uid,
                "email": user.email,
                "name": user.name,
                "picture": user.picture
            }
        }
    except Exception as exc:
        if frontend_redirect:
            return RedirectResponse(
                url=f"{frontend_redirect}/#auth_error={quote(str(exc) or 'Google authentication failed')}",
                status_code=302,
            )
        raise

    