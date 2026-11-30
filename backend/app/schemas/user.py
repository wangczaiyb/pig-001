import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

UserType = Literal["admin", "teacher", "student", "visitor"]
UserStatus = Literal["active", "disabled", "pending", "locked", "deleted"]


def validate_password_strength(value: str) -> str:
    if len(value) < 8 or len(value) > 72:
        raise ValueError("The password must contain 8–72 characters.")
    if not re.search(r"[A-Z]", value) or not re.search(r"[a-z]", value):
        raise ValueError("The password must contain both uppercase and lowercase letters.")
    if not re.search(r"\d", value):
        raise ValueError("The password must contain at least one number.")
    return value


class UserCreate(BaseModel):
    username: str = Field(min_length=2, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str
    real_name: str = Field(min_length=1, max_length=128)
    email: str | None = Field(default=None, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    organization: str | None = Field(default=None, max_length=255)
    user_type: UserType = "visitor"
    role_codes: list[str] = Field(default_factory=lambda: ["visitor"], min_length=1)
    status: UserStatus = "active"
    bio: str | None = None
    research_direction: str | None = Field(default=None, max_length=255)

    _password = field_validator("password")(validate_password_strength)


class UserUpdate(BaseModel):
    real_name: str | None = Field(default=None, max_length=128)
    email: str | None = Field(default=None, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    organization: str | None = Field(default=None, max_length=255)
    user_type: UserType | None = None
    role_codes: list[str] | None = None
    status: UserStatus | None = None
    bio: str | None = None
    research_direction: str | None = Field(default=None, max_length=255)


class PasswordReset(BaseModel):
    new_password: str
    _password = field_validator("new_password")(validate_password_strength)


class StatusUpdate(BaseModel):
    status: Literal["active", "disabled"]


class ProfileUpdate(BaseModel):
    real_name: str | None = Field(default=None, max_length=128)
    email: str | None = Field(default=None, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    organization: str | None = Field(default=None, max_length=255)
    bio: str | None = None
    research_direction: str | None = Field(default=None, max_length=255)
    avatar_url: str | None = Field(default=None, max_length=500)


class ChangePassword(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str | None = None

    @model_validator(mode="after")
    def validate_password(self):
        validate_password_strength(self.new_password)
        if self.confirm_password is not None and self.new_password != self.confirm_password:
            raise ValueError("The new password and confirmation do not match.")
        if self.old_password == self.new_password:
            raise ValueError("The new password must differ from the current password.")
        return self


class UserOut(BaseModel):
    user_id: int
    username: str
    real_name: str | None
    email: str | None
    phone: str | None
    organization: str | None
    user_type: str
    roles: list[str]
    permissions: list[str] = Field(default_factory=list)
    status: str
    avatar_url: str | None
    bio: str | None
    research_direction: str | None
    last_login_at: datetime | None
    last_login_ip: str | None
    created_at: datetime | None
    updated_at: datetime | None


class PaginatedUsers(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[UserOut]
