from fastapi import HTTPException
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models.users import users
from backend.schemas.auth import LoginRequest, RegistrationRequest
from backend.services.jwt_service import create_access_token


password_hasher = PasswordHash.recommended()
_DUMMY_PASSWORD_HASH = password_hasher.hash("not-a-real-user-password")


def _auth_response(user: users) -> dict:
    return {
        "access_token": create_access_token(user.uid),
        "token_type": "bearer",
        "user": {
            "id": user.uid,
            "email": user.email,
            "name": user.name,
            "picture": user.picture,
        },
    }


def register(payload: RegistrationRequest, db: Session) -> dict:
    email = str(payload.email)
    if db.query(users).filter(users.email == email).first():
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    user = users(
        google_id=None,
        password_hash=password_hasher.hash(payload.password.get_secret_value()),
        email=email,
        name=(payload.name or "").strip() or email.split("@", 1)[0],
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.query(users).filter(users.email == email).first():
            raise HTTPException(
                status_code=409,
                detail="An account with this email already exists.",
            )
        raise

    db.refresh(user)
    return _auth_response(user)


def login(payload: LoginRequest, db: Session) -> dict:
    email = str(payload.email)
    user = db.query(users).filter(users.email == email).first()
    stored_hash = user.password_hash if user and user.password_hash else _DUMMY_PASSWORD_HASH
    password_matches = password_hasher.verify(
        payload.password.get_secret_value(),
        stored_hash,
    )
    if not user or not user.password_hash or not password_matches:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    return _auth_response(user)
