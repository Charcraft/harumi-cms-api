from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, examples=["harumi@harumi.dev"])
    password: str = Field(..., min_length=4, examples=["HarumiCMS2026!"])


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=10)


class UserProfileOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    avatar_url: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfileOut
