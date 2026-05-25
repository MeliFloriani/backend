from datetime import datetime
from typing import Optional

from pydantic import EmailStr
from sqlmodel import Field, SQLModel


class UsuarioRead(SQLModel):
    id: int
    nombre: str
    apellido: Optional[str] = None
    email: EmailStr
    celular: Optional[str] = None
    roles: list[str]
    activo: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None


class UsuariosListResponse(SQLModel):
    items: list[UsuarioRead]
    total: int


class UsuarioCreate(SQLModel):
    nombre: str = Field(min_length=2, max_length=80)
    apellido: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    celular: Optional[str] = Field(default=None, max_length=20)
    roles: Optional[list[str]] = None


class UsuarioUpdate(SQLModel):
    nombre: Optional[str] = Field(default=None, min_length=2, max_length=80)
    apellido: Optional[str] = Field(default=None, min_length=2, max_length=80)
    email: Optional[EmailStr] = None
    celular: Optional[str] = Field(default=None, max_length=20)
    roles: Optional[list[str]] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class UsuarioRoleAssign(SQLModel):
    rol_codigo: str = Field(min_length=1, max_length=20)


class UsuarioRolesUpdate(SQLModel):
    roles: list[str] = Field(min_length=1)
