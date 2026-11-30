"""账号管理、对象级权限与审计日志。"""
from datetime import datetime
from typing import Iterable

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import get_password_hash
from app.db.auth_models import (
    AuthLoginLog,
    AuthOperationLog,
    AuthRole,
    AuthUser,
    AuthUserSession,
    auth_user_roles,
)


def serialize_user(user: AuthUser) -> dict:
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
        "last_login_at": user.last_login_at,
        "last_login_ip": user.last_login_ip,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


def write_operation_log(
    db: Session,
    actor: AuthUser,
    action: str,
    target_id: int | str | None,
    detail: str,
    ip_address: str | None,
    target_type: str = "auth_user",
) -> None:
    db.add(
        AuthOperationLog(
            user_id=actor.user_id,
            username=actor.username,
            action=action,
            module_code="user" if target_type == "auth_user" else "profile",
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            detail=detail,
            ip_address=ip_address,
        )
    )


def _load_user(db: Session, user_id: int) -> AuthUser:
    user = db.scalar(
        select(AuthUser)
        .options(selectinload(AuthUser.roles).selectinload(AuthRole.permissions))
        .where(AuthUser.user_id == user_id, AuthUser.is_deleted == 0)
    )
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    return user


def _is_super(user: AuthUser) -> bool:
    return "super_admin" in user.role_codes


def _guard_target(actor: AuthUser, target: AuthUser) -> None:
    if not _is_super(actor) and _is_super(target):
        raise HTTPException(status_code=403, detail="Administrators cannot manage super-administrator accounts.")


def _ensure_not_last_super(db: Session, target: AuthUser) -> None:
    if not _is_super(target):
        return
    count = db.scalar(
        select(func.count(AuthUser.user_id))
        .select_from(AuthUser)
        .join(auth_user_roles, auth_user_roles.c.user_id == AuthUser.user_id)
        .join(AuthRole, AuthRole.role_id == auth_user_roles.c.role_id)
        .where(
            AuthRole.role_code == "super_admin",
            AuthUser.is_deleted == 0,
            AuthUser.status == "active",
        )
    )
    if (count or 0) <= 1:
        raise HTTPException(status_code=409, detail="The final active super-administrator cannot be deleted or disabled.")


def _resolve_roles(db: Session, role_codes: Iterable[str], actor: AuthUser) -> list[AuthRole]:
    codes = set(role_codes)
    if not codes:
        raise HTTPException(status_code=422, detail="Select at least one role.")
    if not _is_super(actor) and ("super_admin" in codes or "admin" in codes):
        raise HTTPException(status_code=403, detail="Administrators may assign researcher, student, or visitor roles only.")
    roles = list(db.scalars(select(AuthRole).where(AuthRole.role_code.in_(codes))).all())
    if len(roles) != len(codes):
        raise HTTPException(status_code=422, detail="The request contains an unknown role.")
    return roles


def list_users(
    db: Session,
    keyword: str | None,
    role_code: str | None,
    user_type: str | None,
    user_status: str | None,
    page: int,
    page_size: int,
) -> dict:
    stmt = select(AuthUser).options(
        selectinload(AuthUser.roles).selectinload(AuthRole.permissions)
    ).where(AuthUser.is_deleted == 0)
    count_stmt = select(func.count(func.distinct(AuthUser.user_id))).where(AuthUser.is_deleted == 0)
    if role_code:
        stmt = stmt.join(AuthUser.roles).where(AuthRole.role_code == role_code)
        count_stmt = count_stmt.join(AuthUser.roles).where(AuthRole.role_code == role_code)
    if keyword:
        condition = or_(
            AuthUser.username.like(f"%{keyword}%"),
            AuthUser.real_name.like(f"%{keyword}%"),
            AuthUser.email.like(f"%{keyword}%"),
            AuthUser.organization.like(f"%{keyword}%"),
        )
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)
    if user_type:
        stmt = stmt.where(AuthUser.user_type == user_type)
        count_stmt = count_stmt.where(AuthUser.user_type == user_type)
    if user_status:
        stmt = stmt.where(AuthUser.status == user_status)
        count_stmt = count_stmt.where(AuthUser.status == user_status)
    total = db.scalar(count_stmt) or 0
    users = list(
        db.scalars(
            stmt.distinct().order_by(AuthUser.user_id.desc()).offset((page - 1) * page_size).limit(page_size)
        ).all()
    )
    return {"total": total, "page": page, "page_size": page_size, "items": [serialize_user(u) for u in users]}


def create_user(db: Session, data, actor: AuthUser, ip_address: str | None) -> AuthUser:
    if not _is_super(actor) and data.user_type == "admin":
        raise HTTPException(status_code=403, detail="Administrators cannot create other administrator accounts.")
    if db.scalar(select(AuthUser).where(AuthUser.username == data.username)):
        raise HTTPException(status_code=409, detail="The username already exists.")
    if data.email and db.scalar(select(AuthUser).where(AuthUser.email == data.email)):
        raise HTTPException(status_code=409, detail="The email address already exists.")
    user = AuthUser(
        username=data.username,
        password_hash=get_password_hash(data.password),
        real_name=data.real_name,
        email=data.email or None,
        phone=data.phone,
        organization=data.organization,
        user_type=data.user_type,
        status=data.status,
        bio=data.bio,
        research_direction=data.research_direction,
        created_by=actor.user_id,
        updated_by=actor.user_id,
        password_changed_at=datetime.now(),
        roles=_resolve_roles(db, data.role_codes, actor),
    )
    db.add(user)
    db.flush()
    write_operation_log(db, actor, "user.create", user.user_id, f"Created account {user.username}.", ip_address)
    db.commit()
    return _load_user(db, user.user_id)


def update_user(db: Session, user_id: int, data, actor: AuthUser, ip_address: str | None) -> AuthUser:
    user = _load_user(db, user_id)
    _guard_target(actor, user)
    changes = data.model_dump(exclude_unset=True)
    if user_id == actor.user_id and changes.get("status") in {"disabled", "deleted"}:
        raise HTTPException(status_code=409, detail="You cannot disable or delete your own active account.")
    if not _is_super(actor) and changes.get("user_type") == "admin":
        raise HTTPException(status_code=403, detail="Administrators cannot create or assign administrator privileges.")
    if "email" in changes and changes["email"]:
        exists = db.scalar(
            select(AuthUser).where(AuthUser.email == changes["email"], AuthUser.user_id != user_id)
        )
        if exists:
            raise HTTPException(status_code=409, detail="This email address is already used by another account.")
    for optional_field in ("email", "phone", "organization", "research_direction"):
        if optional_field in changes and changes[optional_field] == "":
            changes[optional_field] = None
    if "role_codes" in changes:
        new_codes = set(changes.pop("role_codes") or [])
        if _is_super(user) and "super_admin" not in new_codes:
            _ensure_not_last_super(db, user)
        user.roles = _resolve_roles(db, new_codes, actor)
    if changes.get("status") in {"disabled", "deleted"}:
        _ensure_not_last_super(db, user)
    for field, value in changes.items():
        setattr(user, field, value)
    user.updated_by = actor.user_id
    write_operation_log(db, actor, "user.update", user_id, f"Updated account {user.username}.", ip_address)
    db.commit()
    return _load_user(db, user_id)


def reset_password(db: Session, user_id: int, password: str, actor: AuthUser, ip_address: str | None) -> None:
    user = _load_user(db, user_id)
    _guard_target(actor, user)
    user.password_hash = get_password_hash(password)
    user.password_changed_at = datetime.now()
    user.failed_login_count = 0
    user.locked_until = None
    if user.status == "locked":
        user.status = "active"
    db.execute(
        AuthUserSession.__table__.update()
        .where(AuthUserSession.user_id == user_id, AuthUserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now())
    )
    write_operation_log(db, actor, "user.reset_password", user_id, f"Reset the password for {user.username}.", ip_address)
    db.commit()


def change_status(db: Session, user_id: int, status: str, actor: AuthUser, ip_address: str | None) -> AuthUser:
    if user_id == actor.user_id and status == "disabled":
        raise HTTPException(status_code=409, detail="You cannot disable your own active account.")
    user = _load_user(db, user_id)
    _guard_target(actor, user)
    if status == "disabled":
        _ensure_not_last_super(db, user)
        db.execute(
            AuthUserSession.__table__.update()
            .where(AuthUserSession.user_id == user_id, AuthUserSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now())
        )
    user.status = status
    user.updated_by = actor.user_id
    write_operation_log(db, actor, "user.status", user_id, f"Changed account status to {status}.", ip_address)
    db.commit()
    return _load_user(db, user_id)


def delete_user(db: Session, user_id: int, actor: AuthUser, ip_address: str | None) -> None:
    if user_id == actor.user_id:
        raise HTTPException(status_code=409, detail="You cannot delete your own active account.")
    user = _load_user(db, user_id)
    _guard_target(actor, user)
    _ensure_not_last_super(db, user)
    user.is_deleted = 1
    user.status = "deleted"
    db.execute(
        AuthUserSession.__table__.update()
        .where(AuthUserSession.user_id == user_id, AuthUserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now())
    )
    user.updated_by = actor.user_id
    write_operation_log(db, actor, "user.delete", user_id, f"Soft-deleted account {user.username}.", ip_address)
    db.commit()


def list_login_logs(
    db: Session,
    username: str | None,
    login_status: str | None,
    start_date: datetime | None,
    end_date: datetime | None,
    page: int,
    page_size: int,
) -> dict:
    conditions = []
    if username:
        conditions.append(AuthLoginLog.username.like(f"%{username}%"))
    if login_status:
        conditions.append(AuthLoginLog.login_status == login_status)
    if start_date:
        conditions.append(AuthLoginLog.created_at >= start_date)
    if end_date:
        conditions.append(AuthLoginLog.created_at <= end_date)
    total = db.scalar(select(func.count(AuthLoginLog.log_id)).where(*conditions)) or 0
    rows = db.scalars(
        select(AuthLoginLog)
        .where(*conditions)
        .order_by(AuthLoginLog.log_id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [
        {"log_id": r.log_id, "username": r.username, "login_status": r.login_status,
         "ip_address": r.ip_address, "user_agent": r.user_agent, "message": r.message,
         "created_at": r.created_at} for r in rows
    ]}


def list_operation_logs(db: Session, page: int, page_size: int) -> dict:
    total = db.scalar(select(func.count(AuthOperationLog.log_id))) or 0
    rows = db.scalars(
        select(AuthOperationLog).order_by(AuthOperationLog.log_id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [
        {"log_id": r.log_id, "username": r.username, "action": r.action,
         "module_code": r.module_code, "target_type": r.target_type, "target_id": r.target_id,
         "detail": r.detail, "ip_address": r.ip_address, "created_at": r.created_at} for r in rows
    ]}
