"""当前用户个人资料与密码管理。"""
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.db.auth_models import AuthUser, AuthUserSession
from app.services.user_service import serialize_user, write_operation_log


def update_profile(db: Session, user: AuthUser, data, ip_address: str | None) -> dict:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("email"):
        exists = db.scalar(
            select(AuthUser).where(AuthUser.email == changes["email"], AuthUser.user_id != user.user_id)
        )
        if exists:
            raise HTTPException(status_code=409, detail="This email address is already used by another account.")
    for field, value in changes.items():
        setattr(user, field, value)
    user.updated_by = user.user_id
    write_operation_log(db, user, "profile.update", user.user_id, "Updated personal profile.", ip_address, "profile")
    db.commit()
    db.refresh(user)
    return serialize_user(user)


def change_password(db: Session, user: AuthUser, old_password: str, new_password: str, ip_address: str | None) -> None:
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(status_code=400, detail="The current password is incorrect.")
    user.password_hash = get_password_hash(new_password)
    user.password_changed_at = datetime.now()
    write_operation_log(db, user, "profile.change_password", user.user_id, "Changed personal password.", ip_address, "profile")
    db.execute(
        AuthUserSession.__table__.update()
        .where(AuthUserSession.user_id == user.user_id, AuthUserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now())
    )
    db.commit()
