from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlmodel import Field, SQLModel


class DetallePedidoCreate(SQLModel):
    producto_id: int = Field(gt=0)
    cantidad: int = Field(gt=0)


class PedidoCreate(SQLModel):
    direccion_id: Optional[int] = Field(default=None, gt=0)
    forma_pago_codigo: str = Field(min_length=1, max_length=20)
    notas: Optional[str] = Field(default=None, max_length=1000)
    detalles: list[DetallePedidoCreate] = Field(min_length=1)


class PedidoEstadoUpdate(SQLModel):
    estado_codigo: str = Field(min_length=1, max_length=20)
    motivo: Optional[str] = Field(default=None, max_length=500)


class PedidoCancelar(SQLModel):
    motivo: Optional[str] = Field(default=None, max_length=500)


class FormaPagoRead(SQLModel):
    codigo: str
    descripcion: str
    habilitado: bool

    class Config:
        from_attributes = True


class EstadoPedidoRead(SQLModel):
    codigo: str
    descripcion: str
    orden: int
    es_terminal: bool

    class Config:
        from_attributes = True


class DetallePedidoRead(SQLModel):
    id: int
    pedido_id: int
    producto_id: int
    cantidad: int
    precio_unitario: Decimal
    nombre_producto: str
    subtotal: Decimal
    created_at: datetime

    class Config:
        from_attributes = True


class HistorialEstadoPedidoRead(SQLModel):
    id: int
    pedido_id: int
    estado_anterior_codigo: Optional[str]
    estado_nuevo_codigo: str
    usuario_id: int
    motivo: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class PedidoUsuarioRead(SQLModel):
    id: int
    nombre: str
    apellido: str
    email: str

    class Config:
        from_attributes = True


class PedidoDireccionEntregaRead(SQLModel):
    id: int
    alias: Optional[str]
    etiqueta: Optional[str]
    linea1: str
    linea2: Optional[str]
    ciudad: str
    provincia: Optional[str]
    codigo_postal: Optional[str]

    class Config:
        from_attributes = True


class PedidoFormaPagoRead(SQLModel):
    codigo: str
    descripcion: str

    class Config:
        from_attributes = True


class PedidoEstadoActualRead(SQLModel):
    codigo: str
    descripcion: str

    class Config:
        from_attributes = True


class PedidoRead(SQLModel):
    id: int
    usuario_id: int
    usuario: Optional[PedidoUsuarioRead] = None
    direccion_id: Optional[int]
    direccion_entrega: Optional[PedidoDireccionEntregaRead] = None
    forma_pago_codigo: str
    forma_pago: Optional[PedidoFormaPagoRead] = None
    estado_codigo: str
    estado_actual: Optional[PedidoEstadoActualRead] = None
    subtotal: Decimal
    descuento: Decimal
    costo_envio: Decimal
    total: Decimal
    notas: Optional[str]
    created_at: datetime
    updated_at: datetime
    detalles: list[DetallePedidoRead] = Field(default_factory=list)
    historial: list[HistorialEstadoPedidoRead] = Field(default_factory=list)

    class Config:
        from_attributes = True
