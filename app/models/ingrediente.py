from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

from app.models.links import ProductoIngrediente

if TYPE_CHECKING:
    from app.models.producto import Producto


class Ingrediente(SQLModel, table=True):
    """Ingrediente de un producto."""

    __tablename__ = "ingrediente"

    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=100, unique=True)
    descripcion: Optional[str] = None
    es_alergeno: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    productos: List["Producto"] = Relationship(
        link_model=ProductoIngrediente,
        back_populates="ingredientes",
    )
