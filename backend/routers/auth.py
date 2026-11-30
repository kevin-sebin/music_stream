from fastapi import APIRouter, Request, Depends
from backend.schemas.auth import LoginRequest, RegistrationRequest
from backend.services import auth_service
from backend.services import password_auth_service
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.services.auth_dependency import get_current_user

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

@router.get("/google/login")
async def google_login(request: Request):
    return await auth_service.google_login(request)

@router.get('/google/callback')
async def google_callback(request: Request, db: Session = Depends(get_db)):
    return await auth_service.google_callback(request, db)

@router.post("/register", status_code=201)
def register(payload: RegistrationRequest, db: Session = Depends(get_db)):
    return password_auth_service.register(payload, db)

@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return password_auth_service.login(payload, db)

@router.get("/me")
def get_me(current_user = Depends(get_current_user)):
    return {
        "id": current_user.uid,
        "email": current_user.email,
        "name": current_user.name,
        "picture": current_user.picture,
    }
