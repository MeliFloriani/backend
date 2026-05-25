from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, Numeric
from sqlmodel import Field, Relationship, SQLModel

from app.models.links import ProductoCategoria, ProductoIngrediente

if TYPE_CHECKING:
    from app.models.categoria import Categoria
    from app.models.ingrediente import Ingrediente
    from app.models.pedido import DetallePedido


class Producto(SQLModel, table=True):
    """Producto del catálogo."""

    __tablename__ = "producto"

    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=150)
    descripcion: Optional[str] = Field(default=None)
    precio_base: float = Field(
        sa_column=Column(Numeric(10, 2), nullable=False)
    )
    imagenes_url: Optional[str] = Field(default=None)
    tiempo_prep_min: Optional[int] = Field(default=None)
    stock_cantidad: int = Field(default=0)
    disponible: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    categorias: List["Categoria"] = Relationship(
        link_model=ProductoCategoria,
        back_populates="productos",
    )
    ingredientes: List["Ingrediente"] = Relationship(
        link_model=ProductoIngrediente,
        back_populates="productos",
    )
    detalles_pedido: List["DetallePedido"] = Relationship(
        back_populates="producto",
    )
