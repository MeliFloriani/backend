from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field


# ==========================================
# PRODUCTO SCHEMAS
# ==========================================
class ProductoBase(SQLModel):
    """Base schema for Producto."""
    nombre: str = Field(min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=1000)
    precio_base: float = Field(ge=0)
    imagenes_url: Optional[str] = Field(default=None)
    tiempo_prep_min: Optional[int] = Field(default=None, ge=0)
    stock_cantidad: int = Field(default=0, ge=0)
    disponible: bool = Field(default=True)


class ProductoCreate(ProductoBase):
    """Schema for creating a Producto."""
    categoria_ids: List[int] = Field(default_factory=list)
    ingrediente_ids: List[int] = Field(default_factory=list)


class ProductoUpdate(SQLModel):
    """Schema for updating a Producto."""
    nombre: Optional[str] = Field(default=None, min_length=1, max_length=150)
    descripcion: Optional[str] = Field(default=None, max_length=1000)
    precio_base: Optional[float] = Field(default=None, gt=0)
    imagenes_url: Optional[str] = Field(default=None)
    tiempo_prep_min: Optional[int] = Field(default=None, ge=0)
    stock_cantidad: Optional[int] = Field(default=None, ge=0)
    disponible: Optional[bool] = Field(default=None)
    categoria_ids: Optional[List[int]] = Field(default=None)
    ingrediente_ids: Optional[List[int]] = Field(default=None)


class ProductoStockUpdate(SQLModel):
    """Schema for updating only Producto stock."""
    stock_cantidad: int = Field(ge=0)


class ProductoRead(SQLModel):
    """Schema for reading a Producto (basic)."""
    id: int
    nombre: str
    descripcion: Optional[str]
    precio_base: float
    imagenes_url: Optional[str]
    tiempo_prep_min: Optional[int]
    stock_cantidad: int
    disponible: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CategoriaSimple(SQLModel):
    """Schema simple for Categoria in Producto response."""
    id: int
    nombre: str

    class Config:
        from_attributes = True


class IngredienteSimple(SQLModel):
    """Schema simple for Ingrediente in Producto response."""
    id: int
    nombre: str
    es_alergeno: bool

    class Config:
        from_attributes = True


class ProductoIngredienteData(SQLModel):
    """Schema for ingrediente data in Producto response."""
    id: int
    nombre: str
    es_alergeno: bool
    es_removible: bool = False


class ProductoConRelaciones(ProductoRead):
    """Schema for reading a Producto with relationships."""
    categoria_ids: List[int] = []
    ingredientes: List[ProductoIngredienteData] = []

    class Config:
        from_attributes = True
