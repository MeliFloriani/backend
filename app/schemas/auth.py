from datetime import datetime
from typing import Optional

from pydantic import EmailStr
from sqlmodel import Field, SQLModel


class RegisterRequest(SQLModel):
    nombre: str = Field(min_length=2, max_length=80)
    apellido: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    celular: Optional[str] = Field(default=None, max_length=20)


class LoginRequest(SQLModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RefreshRequest(SQLModel):
    refresh_token: str = Field(min_length=20)


class LogoutRequest(SQLModel):
    refresh_token: str = Field(min_length=20)


class TokenResponse(SQLModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(SQLModel):
    id: int
    nombre: str
    apellido: str
    email: EmailStr
    celular: Optional[str]
    roles: list[str]
    created_at: datetime
