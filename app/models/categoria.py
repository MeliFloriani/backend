from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

from app.models.links import ProductoCategoria

if TYPE_CHECKING:
    from app.models.producto import Producto


class Categoria(SQLModel, table=True):
    """Categoría de productos con soporte jerárquico (subcategorías)."""

    __tablename__ = "categoria"

    id: Optional[int] = Field(default=None, primary_key=True)
    parent_id: Optional[int] = Field(default=None, foreign_key="categoria.id")
    nombre: str = Field(max_length=100, unique=True)
    descripcion: Optional[str] = None
    imagen_url: Optional[str] = None
    orden_display: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    parent: Optional["Categoria"] = Relationship(
        sa_relationship_kwargs=dict(
            remote_side="Categoria.id",
            back_populates="children",
        )
    )
    children: List["Categoria"] = Relationship(
        sa_relationship_kwargs=dict(back_populates="parent")
    )

    productos: List["Producto"] = Relationship(
        link_model=ProductoCategoria,
        back_populates="categorias",
    )
