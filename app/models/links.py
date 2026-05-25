from datetime import datetime

from sqlmodel import Field, SQLModel


class ProductoCategoria(SQLModel, table=True):
    """Relación N:N entre Producto y Categoria."""

    __tablename__ = "producto_categoria"

    producto_id: int = Field(foreign_key="producto.id", primary_key=True)
    categoria_id: int = Field(foreign_key="categoria.id", primary_key=True)
    es_principal: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ProductoIngrediente(SQLModel, table=True):
    """Relación N:N entre Producto e Ingrediente."""

    __tablename__ = "producto_ingrediente"

    producto_id: int = Field(foreign_key="producto.id", primary_key=True)
    ingrediente_id: int = Field(foreign_key="ingrediente.id", primary_key=True)
    es_removible: bool = Field(default=False)
