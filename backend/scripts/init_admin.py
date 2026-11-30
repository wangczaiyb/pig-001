"""创建默认超级管理员；生产环境必须通过环境变量设置高强度密码。"""
from pathlib import Path
import sys

from sqlalchemy import inspect, select

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.core.security import get_password_hash
from app.db.auth_models import AuthRole, AuthUser
from app.db.database import SessionLocal, engine


def main() -> None:
    password = settings.admin_password
    if settings.environment.lower() == "production" and (
        password == "Admin@123456"
        or "change_me" in password.lower()
        or len(password) < 12
    ):
        print("生产环境 ADMIN_PASSWORD 必须修改，且长度至少为 12 位。")
        raise SystemExit(1)
    if not inspect(engine).has_table("auth_users"):
        print("未找到 auth_users，请先执行 backend/sql/auth_schema.sql。")
        raise SystemExit(1)

    with SessionLocal() as db:
        existing = db.scalar(select(AuthUser).where(AuthUser.username == settings.admin_username))
        if existing:
            print(f"默认管理员 {settings.admin_username} 已存在，不重复创建。")
            return
        role = db.scalar(select(AuthRole).where(AuthRole.role_code == "super_admin"))
        if not role:
            print("未找到 super_admin 角色，请先完整执行 auth_schema.sql。")
            raise SystemExit(1)
        user = AuthUser(
            username=settings.admin_username,
            password_hash=get_password_hash(password),
            real_name=settings.admin_real_name,
            user_type="admin",
            status="active",
            password_changed_at=None,
            roles=[role],
        )
        db.add(user)
        db.commit()

    print("默认超级管理员创建成功")
    print(f"username: {settings.admin_username}")
    if settings.environment.lower() != "production":
        print(f"password: {password}")
    print("首次登录后请尽快修改默认密码。")


if __name__ == "__main__":
    main()
