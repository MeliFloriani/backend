from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


# ==========================================
# CATEGORY SCHEMAS
# ==========================================
class CategoriaBase(SQLModel):
    """Base schema for Categoria."""
    nombre: str = Field(min_length=1, max_length=100)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    parent_id: Optional[int] = Field(default=None, ge=1)
    imagen_url: Optional[str] = Field(default=None)
    orden_display: int = Field(default=0)


class CategoriaCreate(CategoriaBase):
    """Schema for creating a Categoria."""
    pass


class CategoriaUpdate(SQLModel):
    """Schema for updating a Categoria."""
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=100)
    descripcion: Optional[str] = Field(default=None, max_length=500)
    parent_id: Optional[int] = Field(default=None, ge=1)
    imagen_url: Optional[str] = Field(default=None)
    orden_display: Optional[int] = Field(default=None)


class CategoriaRead(SQLModel):
    """Schema for reading a Categoria."""
    id: int
    parent_id: Optional[int]
    nombre: str
    descripcion: Optional[str]
    imagen_url: Optional[str]
    orden_display: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True