from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Column, Numeric
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.direccion_entrega import DireccionEntrega
    from app.models.producto import Producto
    from app.models.usuario import Usuario


class FormaPago(SQLModel, table=True):
    """Catálogo de formas de pago disponibles para pedidos."""

    __tablename__ = "forma_pago"

    codigo: str = Field(primary_key=True, max_length=20)
    descripcion: str = Field(max_length=80)
    habilitado: bool = Field(default=True)

    pedidos: List["Pedido"] = Relationship(back_populates="forma_pago")


class EstadoPedido(SQLModel, table=True):
    """Catálogo de estados permitidos para la máquina de estados de pedidos."""

    __tablename__ = "estado_pedido"

    codigo: str = Field(primary_key=True, max_length=20)
    descripcion: str = Field(max_length=80)
    orden: int = Field(index=True)
    es_terminal: bool = Field(default=False)

    pedidos_actuales: List["Pedido"] = Relationship(
        back_populates="estado_actual",
        sa_relationship_kwargs={"foreign_keys": "[Pedido.estado_codigo]"},
    )
    historiales_como_estado_anterior: List["HistorialEstadoPedido"] = Relationship(
        back_populates="estado_anterior",
        sa_relationship_kwargs={
            "foreign_keys": "[HistorialEstadoPedido.estado_anterior_codigo]",
        },
    )
    historiales_como_estado_nuevo: List["HistorialEstadoPedido"] = Relationship(
        back_populates="estado_nuevo",
        sa_relationship_kwargs={
            "foreign_keys": "[HistorialEstadoPedido.estado_nuevo_codigo]",
        },
    )


class Pedido(SQLModel, table=True):
    """Pedido realizado por un usuario."""

    __tablename__ = "pedido"

    id: Optional[int] = Field(default=None, primary_key=True)
    usuario_id: int = Field(foreign_key="usuario.id", index=True)
    direccion_id: Optional[int] = Field(
        default=None,
        foreign_key="direccion_entrega.id",
        index=True,
    )
    forma_pago_codigo: str = Field(foreign_key="forma_pago.codigo", max_length=20)
    estado_codigo: str = Field(foreign_key="estado_pedido.codigo", max_length=20)
    subtotal: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    descuento: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    costo_envio: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    total: Decimal = Field(
        default=Decimal("0.00"),
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    notas: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)

    usuario: "Usuario" = Relationship(back_populates="pedidos")
    direccion_entrega: Optional["DireccionEntrega"] = Relationship(
        back_populates="pedidos",
        sa_relationship_kwargs={"foreign_keys": "[Pedido.direccion_id]"},
    )
    forma_pago: "FormaPago" = Relationship(back_populates="pedidos")
    estado_actual: "EstadoPedido" = Relationship(
        back_populates="pedidos_actuales",
        sa_relationship_kwargs={"foreign_keys": "[Pedido.estado_codigo]"},
    )
    detalles: List["DetallePedido"] = Relationship(back_populates="pedido")
    historial: List["HistorialEstadoPedido"] = Relationship(back_populates="pedido")


class DetallePedido(SQLModel, table=True):
    """Detalle append-only con snapshot de producto al momento de comprar."""

    __tablename__ = "detalle_pedido"

    id: Optional[int] = Field(default=None, primary_key=True)
    pedido_id: int = Field(foreign_key="pedido.id", index=True)
    producto_id: int = Field(foreign_key="producto.id", index=True)
    cantidad: int = Field(ge=1)
    precio_unitario: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    nombre_producto: str = Field(max_length=200)
    subtotal: Decimal = Field(
        sa_column=Column(Numeric(10, 2), nullable=False),
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    pedido: "Pedido" = Relationship(back_populates="detalles")
    producto: "Producto" = Relationship(back_populates="detalles_pedido")


class HistorialEstadoPedido(SQLModel, table=True):
    """Historial append-only de cambios de estado de un pedido."""

    __tablename__ = "historial_estado_pedido"

    id: Optional[int] = Field(default=None, primary_key=True)
    pedido_id: int = Field(foreign_key="pedido.id", index=True)
    estado_anterior_codigo: Optional[str] = Field(
        default=None,
        foreign_key="estado_pedido.codigo",
        max_length=20,
    )
    estado_nuevo_codigo: str = Field(foreign_key="estado_pedido.codigo", max_length=20)
    usuario_id: int = Field(foreign_key="usuario.id", index=True)
    motivo: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    pedido: "Pedido" = Relationship(back_populates="historial")
    estado_anterior: Optional["EstadoPedido"] = Relationship(
        back_populates="historiales_como_estado_anterior",
        sa_relationship_kwargs={
            "foreign_keys": "[HistorialEstadoPedido.estado_anterior_codigo]",
        },
    )
    estado_nuevo: "EstadoPedido" = Relationship(
        back_populates="historiales_como_estado_nuevo",
        sa_relationship_kwargs={
            "foreign_keys": "[HistorialEstadoPedido.estado_nuevo_codigo]",
        },
    )
    usuario: "Usuario" = Relationship(back_populates="historiales_estado_pedido")
