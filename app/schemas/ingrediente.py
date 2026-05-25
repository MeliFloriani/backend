from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field


# ==========================================
# INGREDIENTE SCHEMAS
# ==========================================
class IngredienteBase(SQLModel):
    """Base schema for Ingrediente."""
    nombre: str = Field(min_length=1, max_length=100)
    descripcion: Optional[str] = Field(default=None)
    es_alergeno: bool = Field(default=False)


class IngredienteCreate(IngredienteBase):
    """Schema for creating an Ingrediente."""
    pass


class IngredienteUpdate(SQLModel):
    """Schema for updating an Ingrediente."""
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=100)
    descripcion: Optional[str] = Field(default=None)
    es_alergeno: Optional[bool] = Field(default=None)


class IngredienteRead(SQLModel):
    """Schema for reading an Ingrediente."""
    id: int
    nombre: str
    descripcion: Optional[str]
    es_alergeno: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime]

    class Config:
        from_attributes = True
