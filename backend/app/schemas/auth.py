from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=1, max_length=72)


class UserIdentity(BaseModel):
    user_id: int
    username: str
    real_name: str | None = None
    email: str | None = None
    phone: str | None = None
    organization: str | None = None
    user_type: str
    roles: list[str]
    permissions: list[str]
    status: str
    avatar_url: str | None = None
    bio: str | None = None
    research_direction: str | None = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserIdentity


class MessageResponse(BaseModel):
    message: str
