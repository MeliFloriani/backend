from typing import Generator, Optional

from sqlmodel import Session

from app.core.database import engine
from app.repositories import (
    CategoriaRepository,
    DireccionEntregaRepository,
    IngredienteRepository,
    DetallePedidoRepository,
    EstadoPedidoRepository,
    FormaPagoRepository,
    HistorialEstadoPedidoRepository,
    PedidoRepository,
    ProductoRepository,
    RefreshTokenRepository,
    RolRepository,
    UsuarioRepository,
)


class UnitOfWork:
    """
    Unit of Work pattern for managing database transactions.
    Provides a shared session for all operations within a context.
    """

    def __init__(self):
        self._session: Optional[Session] = None
        self.categorias: Optional[CategoriaRepository] = None
        self.direcciones_entrega: Optional[DireccionEntregaRepository] = None
        self.ingredientes: Optional[IngredienteRepository] = None
        self.pedidos: Optional[PedidoRepository] = None
        self.detalles_pedido: Optional[DetallePedidoRepository] = None
        self.estados_pedido: Optional[EstadoPedidoRepository] = None
        self.formas_pago: Optional[FormaPagoRepository] = None
        self.historial_estados_pedido: Optional[HistorialEstadoPedidoRepository] = None
        self.productos: Optional[ProductoRepository] = None
        self.refresh_tokens: Optional[RefreshTokenRepository] = None
        self.roles: Optional[RolRepository] = None
        self.usuarios: Optional[UsuarioRepository] = None

    def __enter__(self) -> "UnitOfWork":
        self._session = Session(engine)
        self.categorias = CategoriaRepository(self._session)
        self.direcciones_entrega = DireccionEntregaRepository(self._session)
        self.ingredientes = IngredienteRepository(self._session)
        self.pedidos = PedidoRepository(self._session)
        self.detalles_pedido = DetallePedidoRepository(self._session)
        self.estados_pedido = EstadoPedidoRepository(self._session)
        self.formas_pago = FormaPagoRepository(self._session)
        self.historial_estados_pedido = HistorialEstadoPedidoRepository(self._session)
        self.productos = ProductoRepository(self._session)
        self.refresh_tokens = RefreshTokenRepository(self._session)
        self.roles = RolRepository(self._session)
        self.usuarios = UsuarioRepository(self._session)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            # Centraliza commit/rollback para que los services no dispersen commits parciales.
            if exc_type:
                self.rollback()
            else:
                self.commit()
        finally:
            self.close()

    @property
    def session(self) -> Session:
        """Get the current database session."""
        if self._session is None:
            raise RuntimeError("UnitOfWork not initialized. Use context manager.")
        return self._session

    def commit(self) -> None:
        """Commit the current transaction."""
        if self._session:
            self._session.commit()

    def rollback(self) -> None:
        """Rollback the current transaction."""
        if self._session:
            self._session.rollback()

    def close(self) -> None:
        """Close the session."""
        if self._session:
            self._session.close()

        self._session = None
        self.categorias = None
        self.direcciones_entrega = None
        self.ingredientes = None
        self.pedidos = None
        self.detalles_pedido = None
        self.estados_pedido = None
        self.formas_pago = None
        self.historial_estados_pedido = None
        self.productos = None
        self.refresh_tokens = None
        self.roles = None
        self.usuarios = None


def get_uow() -> Generator[UnitOfWork, None, None]:
    """
    Dependency for getting an initialized Unit of Work instance.
    Usage:
        @router.get("/")
        def endpoint(uow: UnitOfWork = Depends(get_uow)):
            # work with uow.session and uow repositories
    """
    with UnitOfWork() as uow:
        yield uow
