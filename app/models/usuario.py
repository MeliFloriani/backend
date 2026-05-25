from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.direccion_entrega import DireccionEntrega
    from app.models.pedido import HistorialEstadoPedido, Pedido
    from app.models.usuario_rol import UsuarioRol


class Usuario(SQLModel, table=True):
    """Usuario del sistema para autenticación y autorización."""

    __tablename__ = "usuario"

    id: Optional[int] = Field(default=None, primary_key=True)
    nombre: str = Field(max_length=80)
    apellido: str = Field(max_length=80)
    email: str = Field(max_length=254, unique=True, index=True)
    celular: Optional[str] = Field(default=None, max_length=20)
    password_hash: str = Field(max_length=60)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    roles_asignados: List["UsuarioRol"] = Relationship(
        back_populates="usuario",
        sa_relationship_kwargs={"foreign_keys": "[UsuarioRol.usuario_id]"},
    )
    roles_otorgados: List["UsuarioRol"] = Relationship(
        back_populates="asignado_por",
        sa_relationship_kwargs={"foreign_keys": "[UsuarioRol.asignado_por_id]"},
    )
    pedidos: List["Pedido"] = Relationship(back_populates="usuario")
    direcciones_entrega: List["DireccionEntrega"] = Relationship(
        back_populates="usuario",
    )
    historiales_estado_pedido: List["HistorialEstadoPedido"] = Relationship(
        back_populates="usuario",
    )
