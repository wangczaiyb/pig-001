from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.auth import client_meta
from app.core.security import require_admin
from app.db.database import get_db
from app.schemas.auth import MessageResponse
from app.schemas.user import PaginatedUsers, PasswordReset, StatusUpdate, UserCreate, UserOut, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["user management"])


@router.get("", response_model=PaginatedUsers)
def users(
    keyword: str | None = None,
    role_code: str | None = None,
    user_type: str | None = None,
    user_status: str | None = Query(default=None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.list_users(db, keyword, role_code, user_type, user_status, page, page_size)


@router.get("/login-logs")
def login_logs(
    username: str | None = None,
    login_status: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.list_login_logs(
        db, username, login_status, start_date, end_date, page, page_size
    )


@router.get("/operation-logs")
def operation_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    return user_service.list_operation_logs(db, page, page_size)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return user_service.serialize_user(
        user_service.create_user(db, payload, admin, ip_address)
    )


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return user_service.serialize_user(
        user_service.update_user(db, user_id, payload, admin, ip_address)
    )


@router.put("/{user_id}/reset-password", response_model=MessageResponse)
def reset_password(
    user_id: int,
    payload: PasswordReset,
    request: Request,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    user_service.reset_password(db, user_id, payload.new_password, admin, ip_address)
    return {"message": "Password reset successfully."}


@router.put("/{user_id}/status", response_model=UserOut)
def update_status(
    user_id: int,
    payload: StatusUpdate,
    request: Request,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    return user_service.serialize_user(
        user_service.change_status(db, user_id, payload.status, admin, ip_address)
    )


@router.delete("/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: int,
    request: Request,
    admin=Depends(require_admin),
    db: Session = Depends(get_db),
):
    ip_address, _ = client_meta(request)
    user_service.delete_user(db, user_id, admin, ip_address)
    return {"message": "User account deleted."}
