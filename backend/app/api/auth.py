from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, get_current_user, oauth2_scheme
from app.db.database import get_db
from app.schemas.auth import LoginRequest, LoginResponse, MessageResponse, UserIdentity
from app.services.auth_service import authenticate_user, revoke_session, serialize_identity

router = APIRouter(prefix="/auth", tags=["authentication"])


def client_meta(request: Request) -> tuple[str | None, str | None]:
    forwarded = request.headers.get("x-forwarded-for")
    ip_address = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else None)
    return ip_address, request.headers.get("user-agent")


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip_address, user_agent = client_meta(request)
    user, token = authenticate_user(
        db, payload.username.strip(), payload.password, ip_address, user_agent
    )
    return {"access_token": token, "token_type": "bearer", "user": serialize_identity(user)}


@router.get("/me", response_model=UserIdentity)
def me(current_user=Depends(get_current_user)):
    return serialize_identity(current_user)


@router.post("/logout", response_model=MessageResponse)
def logout(
    token: str = Depends(oauth2_scheme),
    _current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = decode_access_token(token)
    revoke_session(db, payload["jti"])
    return {"message": "Signed out successfully."}
