from typing import List, Optional

from sqlmodel import Session, select

from app.models import (
    DetallePedido,
    EstadoPedido,
    FormaPago,
    HistorialEstadoPedido,
    Pedido,
)
from app.repositories.base import BaseRepository


class FormaPagoRepository(BaseRepository[FormaPago]):
    """Repositorio del catálogo de formas de pago."""

    def __init__(self, session: Session):
        super().__init__(session, FormaPago)

    def get_by_codigo(self, codigo: str) -> Optional[FormaPago]:
        return self.session.get(FormaPago, codigo.upper())


class EstadoPedidoRepository(BaseRepository[EstadoPedido]):
    """Repositorio del catálogo de estados de pedido."""

    def __init__(self, session: Session):
        super().__init__(session, EstadoPedido)

    def get_by_codigo(self, codigo: str) -> Optional[EstadoPedido]:
        return self.session.get(EstadoPedido, codigo.upper())


class PedidoRepository(BaseRepository[Pedido]):
    """Repositorio de pedidos."""

    def __init__(self, session: Session):
        super().__init__(session, Pedido)

    def get_active(self, pedido_id: int) -> Optional[Pedido]:
        pedido = self.get(pedido_id)
        if pedido and pedido.deleted_at:
            return None
        return pedido

    def list(
        self,
        skip: int = 0,
        limit: int = 50,
        usuario_id: Optional[int] = None,
        estado_codigo: Optional[str] = None,
        forma_pago_codigo: Optional[str] = None,
    ) -> List[Pedido]:
        statement = select(Pedido).where(Pedido.deleted_at == None)

        if usuario_id is not None:
            statement = statement.where(Pedido.usuario_id == usuario_id)
        if estado_codigo:
            statement = statement.where(Pedido.estado_codigo == estado_codigo.upper())
        if forma_pago_codigo:
            statement = statement.where(
                Pedido.forma_pago_codigo == forma_pago_codigo.upper()
            )

        statement = statement.order_by(Pedido.created_at.desc()).offset(skip).limit(limit)
        return list(self.session.exec(statement).all())


class DetallePedidoRepository(BaseRepository[DetallePedido]):
    """Repositorio de detalles de pedido."""

    def __init__(self, session: Session):
        super().__init__(session, DetallePedido)

    def list_by_pedido(self, pedido_id: int) -> List[DetallePedido]:
        statement = (
            select(DetallePedido)
            .where(DetallePedido.pedido_id == pedido_id)
            .order_by(DetallePedido.id)
        )
        return list(self.session.exec(statement).all())


class HistorialEstadoPedidoRepository(BaseRepository[HistorialEstadoPedido]):
    """Repositorio append-only del historial de estados."""

    def __init__(self, session: Session):
        super().__init__(session, HistorialEstadoPedido)

    def list_by_pedido(self, pedido_id: int) -> List[HistorialEstadoPedido]:
        statement = (
            select(HistorialEstadoPedido)
            .where(HistorialEstadoPedido.pedido_id == pedido_id)
            .order_by(HistorialEstadoPedido.created_at, HistorialEstadoPedido.id)
        )
        return list(self.session.exec(statement).all())
