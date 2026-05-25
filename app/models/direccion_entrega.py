from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, Numeric
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.pedido import Pedido
    from app.models.usuario import Usuario


class DireccionEntrega(SQLModel, table=True):
    """Dirección de entrega perteneciente a un usuario."""

    __tablename__ = "direccion_entrega"

    id: Optional[int] = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="usuario.id", index=True)
    alias: Optional[str] = Field(default=None, max_length=50)
    etiqueta: Optional[str] = Field(default=None, max_length=80)
    linea1: str
    linea2: Optional[str] = None
    ciudad: str = Field(max_length=100)
    provincia: Optional[str] = Field(default=None, max_length=100)
    codigo_postal: Optional[str] = Field(default=None, max_length=10)
    latitud: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(9, 6), nullable=True),
    )
    longitud: Optional[Decimal] = Field(
        default=None,
        sa_column=Column(Numeric(9, 6), nullable=True),
    )
    es_principal: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    usuario: "Usuario" = Relationship(back_populates="direcciones_entrega")
    pedidos: List["Pedido"] = Relationship(
        back_populates="direccion_entrega",
        sa_relationship_kwargs={"foreign_keys": "[Pedido.direccion_id]"},
    )
