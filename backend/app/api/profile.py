from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.auth import client_meta
from app.core.security import get_current_user
from app.db.database import get_db
from app.schemas.auth import MessageResponse
from app.schemas.user import ChangePassword, ProfileUpdate, UserOut
from app.services import profile_service
from app.services.user_service import serialize_user

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/me", response_model=UserOut)
def profile(current_user=Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    request: Request,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return profile_service.update_profile(db, current_user, payload, ip_address)


@router.put("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePassword,
    request: Request,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    profile_service.change_password(
        db, current_user, payload.old_password, payload.new_password, ip_address
    )
    return {"message": "Password updated successfully. Please sign in again."}
