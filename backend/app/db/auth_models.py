"""账户模块 ORM；仅映射 auth_* 表，不触碰业务表。"""
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

auth_user_roles = Table(
    "auth_user_roles",
    Base.metadata,
    Column("user_id", BigInteger, ForeignKey("auth_users.user_id"), primary_key=True),
    Column("role_id", BigInteger, ForeignKey("auth_roles.role_id"), primary_key=True),
    Column("assigned_by", BigInteger, nullable=True),
    Column("assigned_at", DateTime, server_default=text("CURRENT_TIMESTAMP")),
)

auth_role_permissions = Table(
    "auth_role_permissions",
    Base.metadata,
    Column("role_id", BigInteger, ForeignKey("auth_roles.role_id"), primary_key=True),
    Column(
        "permission_id",
        BigInteger,
        ForeignKey("auth_permissions.permission_id"),
        primary_key=True,
    ),
    Column("created_at", DateTime, server_default=text("CURRENT_TIMESTAMP")),
)


class AuthUser(Base):
    __tablename__ = "auth_users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    real_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    email: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    user_type: Mapped[str] = mapped_column(String(32), default="visitor")
    status: Mapped[str] = mapped_column(String(32), default="active")
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    research_direction: Mapped[str | None] = mapped_column(String(255), nullable=True)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_login_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_deleted: Mapped[int] = mapped_column(Integer, default=0)
    created_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    updated_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), onupdate=datetime.now
    )
    roles: Mapped[list["AuthRole"]] = relationship(
        secondary=auth_user_roles, back_populates="users", lazy="selectin"
    )

    @property
    def role_codes(self) -> list[str]:
        return [role.role_code for role in self.roles if role.status == "active"]

    @property
    def permission_codes(self) -> list[str]:
        if "super_admin" in self.role_codes:
            return ["*"]
        return sorted(
            {
                permission.permission_code
                for role in self.roles
                for permission in role.permissions
            }
        )


class AuthRole(Base):
    __tablename__ = "auth_roles"
    role_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    role_code: Mapped[str] = mapped_column(String(64), unique=True)
    role_name: Mapped[str] = mapped_column(String(128))
    role_level: Mapped[int] = mapped_column(Integer, default=100)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    users: Mapped[list[AuthUser]] = relationship(
        secondary=auth_user_roles, back_populates="roles"
    )
    permissions: Mapped[list["AuthPermission"]] = relationship(
        secondary=auth_role_permissions, back_populates="roles", lazy="selectin"
    )


class AuthPermission(Base):
    __tablename__ = "auth_permissions"
    permission_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    permission_code: Mapped[str] = mapped_column(String(128), unique=True)
    permission_name: Mapped[str] = mapped_column(String(128))
    module_code: Mapped[str] = mapped_column(String(64))
    module_name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
    roles: Mapped[list[AuthRole]] = relationship(
        secondary=auth_role_permissions, back_populates="permissions"
    )


class AuthLoginLog(Base):
    __tablename__ = "auth_login_logs"
    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    username: Mapped[str] = mapped_column(String(64), index=True)
    login_status: Mapped[str] = mapped_column(String(32))
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    message: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class AuthOperationLog(Base):
    __tablename__ = "auth_operation_logs"
    log_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(128))
    module_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))


class AuthUserSession(Base):
    __tablename__ = "auth_user_sessions"
    session_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    token_jti: Mapped[str] = mapped_column(String(128), unique=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=text("CURRENT_TIMESTAMP"))
