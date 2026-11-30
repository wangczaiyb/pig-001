"""密码哈希、JWT 解析与角色依赖。"""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.database import get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(user_id: int) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    jti = uuid4().hex
    token = jwt.encode(
        {"sub": str(user_id), "jti": jti, "iat": now, "exp": expires_at},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    return token, jti, expires_at.replace(tzinfo=None)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token, settings.secret_key, algorithms=[settings.algorithm]
        )
        if not payload.get("sub") or not payload.get("jti"):
            raise JWTError("missing token claims")
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The authentication session is invalid or has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
):
    from app.db.auth_models import AuthRole, AuthUser, AuthUserSession

    payload = decode_access_token(token)
    session = db.scalar(
        select(AuthUserSession).where(AuthUserSession.token_jti == payload["jti"])
    )
    if not session or session.revoked_at is not None:
        raise HTTPException(status_code=401, detail="The authentication session is no longer valid.")

    user = db.scalar(
        select(AuthUser)
        .options(selectinload(AuthUser.roles).selectinload(AuthRole.permissions))
        .where(
            AuthUser.user_id == int(payload["sub"]), AuthUser.is_deleted == 0
        )
    )
    if not user or user.status != "active":
        raise HTTPException(status_code=401, detail="This account is unavailable.")
    return user


def require_admin(current_user=Depends(get_current_user)):
    if not ({"admin", "super_admin"} & set(current_user.role_codes)):
        raise HTTPException(status_code=403, detail="Administrator privileges are required.")
    return current_user


def require_super_admin(current_user=Depends(get_current_user)):
    if "super_admin" not in current_user.role_codes:
        raise HTTPException(status_code=403, detail="Super-administrator privileges are required.")
    return current_user


def require_data_manager(current_user=Depends(get_current_user)):
    """数据管理中心：超级管理员、管理员和老师可访问。"""
    if not ({"super_admin", "admin", "teacher"} & set(current_user.role_codes)):
        raise HTTPException(status_code=403, detail="You do not have permission to access the Data Management Center.")
    return current_user


def require_data_admin(current_user=Depends(get_current_user)):
    """真实确认动作只允许管理员与超级管理员。"""
    if not ({"super_admin", "admin"} & set(current_user.role_codes)):
        raise HTTPException(status_code=403, detail="Administrator privileges are required to approve an import.")
    return current_user
