"""登录、会话和身份序列化服务。"""
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import create_access_token, verify_password
from app.db.auth_models import (
    AuthLoginLog,
    AuthRole,
    AuthUser,
    AuthUserSession,
)


def serialize_identity(user: AuthUser) -> dict:
    return {
        "user_id": user.user_id,
        "username": user.username,
        "real_name": user.real_name,
        "email": user.email,
        "phone": user.phone,
        "organization": user.organization,
        "user_type": user.user_type,
        "roles": user.role_codes,
        "permissions": user.permission_codes,
        "status": user.status,
        "avatar_url": user.avatar_url,
        "bio": user.bio,
        "research_direction": user.research_direction,
    }


def _write_login_log(
    db: Session,
    username: str,
    login_status: str,
    ip_address: str | None,
    user_agent: str | None,
    message: str,
    user_id: int | None = None,
) -> None:
    db.add(
        AuthLoginLog(
            user_id=user_id,
            username=username,
            login_status=login_status,
            ip_address=ip_address,
            user_agent=user_agent,
            message=message,
        )
    )


def authenticate_user(
    db: Session,
    username: str,
    password: str,
    ip_address: str | None,
    user_agent: str | None,
) -> tuple[AuthUser, str]:
    now = datetime.now()
    user = db.scalar(
        select(AuthUser)
        .options(selectinload(AuthUser.roles).selectinload(AuthRole.permissions))
        .where(AuthUser.username == username, AuthUser.is_deleted == 0)
    )
    if not user:
        _write_login_log(db, username, "failed", ip_address, user_agent, "Invalid username or password.")
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    if user.status == "locked" and user.locked_until and user.locked_until <= now:
        user.status = "active"
        user.locked_until = None
        user.failed_login_count = 0

    if user.status == "disabled":
        _write_login_log(db, username, "disabled", ip_address, user_agent, "Account disabled.", user.user_id)
        db.commit()
        raise HTTPException(status_code=403, detail="This account has been disabled.")
    if user.status == "locked":
        _write_login_log(db, username, "locked", ip_address, user_agent, "Account temporarily locked.", user.user_id)
        db.commit()
        raise HTTPException(status_code=423, detail="The account has been temporarily locked after too many failed sign-in attempts.")
    if user.status != "active":
        _write_login_log(db, username, "failed", ip_address, user_agent, "Account status does not permit sign-in.", user.user_id)
        db.commit()
        raise HTTPException(status_code=403, detail="The current account status does not permit sign-in.")

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        message = f"Invalid username or password ({user.failed_login_count}/5)."
        login_status = "failed"
        if user.failed_login_count >= 5:
            user.status = "locked"
            user.locked_until = now + timedelta(minutes=30)
            message = "Five consecutive failures; account locked for 30 minutes."
            login_status = "locked"
        _write_login_log(db, username, login_status, ip_address, user_agent, message, user.user_id)
        db.commit()
        raise HTTPException(status_code=401, detail=message)

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    user.last_login_ip = ip_address
    token, jti, expires_at = create_access_token(user.user_id)
    db.add(
        AuthUserSession(
            user_id=user.user_id,
            token_jti=jti,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at,
        )
    )
    _write_login_log(db, username, "success", ip_address, user_agent, "Sign-in successful.", user.user_id)
    db.commit()
    db.refresh(user)
    return user, token


def revoke_session(db: Session, token_jti: str) -> None:
    session = db.scalar(select(AuthUserSession).where(AuthUserSession.token_jti == token_jti))
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now()
        db.commit()
