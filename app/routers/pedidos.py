from typing import Annotated, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query

from app.core.auth import require_roles
from app.models import Usuario
from app.schemas.pedido import PedidoCancelar, PedidoCreate, PedidoEstadoUpdate, PedidoRead
from app.services.pedido import PedidoService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/pedidos", tags=["Pedidos"])

Paginacion = Annotated[int, Query(ge=1, le=100, description="Límite de resultados")]
Skip = Annotated[int, Query(ge=0, description="Registros a omitir")]
PedidoId = Annotated[int, Path(ge=1, description="ID del pedido")]
PedidoCreateBody = Annotated[PedidoCreate, Body()]
PedidoEstadoBody = Annotated[PedidoEstadoUpdate, Body()]
PedidoCancelarBody = Annotated[PedidoCancelar, Body()]


def get_pedido_service(uow: UnitOfWork = Depends(get_uow)) -> PedidoService:
    return PedidoService(uow)


def _handle_service_error(error: Exception) -> None:
    if isinstance(error, PermissionError):
        raise HTTPException(status_code=403, detail=str(error))

    message = str(error)
    if "no encontrado" in message.lower():
        raise HTTPException(status_code=404, detail=message)
    if (
        "stock insuficiente" in message.lower()
        or "no disponible" in message.lower()
        or "sin stock" in message.lower()
        or "transici" in message.lower()
        or "cancelar" in message.lower()
        or "ya cancelado" in message.lower()
    ):
        raise HTTPException(status_code=409, detail=message)
    raise HTTPException(status_code=400, detail=message)


@router.get("", response_model=list[PedidoRead])
def listar_pedidos(
    skip: Skip = 0,
    limit: Paginacion = 50,
    estado_codigo: Annotated[
        Optional[str],
        Query(max_length=20, description="Filtrar por estado"),
    ] = None,
    forma_pago_codigo: Annotated[
        Optional[str],
        Query(max_length=20, description="Filtrar por forma de pago"),
    ] = None,
    current_user: Usuario = Depends(require_roles(["ADMIN", "PEDIDOS", "CLIENT"])),
    service: PedidoService = Depends(get_pedido_service),
):
    """Listar pedidos paginados. CLIENT ve propios; ADMIN/PEDIDOS ven todos."""
    return service.listar_pedidos(
        usuario=current_user,
        skip=skip,
        limit=limit,
        estado_codigo=estado_codigo,
        forma_pago_codigo=forma_pago_codigo,
    )


@router.get("/{pedido_id}", response_model=PedidoRead)
def get_pedido(
    pedido_id: PedidoId,
    current_user: Usuario = Depends(require_roles(["ADMIN", "PEDIDOS", "CLIENT"])),
    service: PedidoService = Depends(get_pedido_service),
):
    """Obtener un pedido por ID."""
    try:
        return service.obtener_pedido(pedido_id, current_user)
    except (ValueError, PermissionError) as e:
        _handle_service_error(e)


@router.post("", response_model=PedidoRead, status_code=201)
def create_pedido(
    data: PedidoCreateBody,
    current_user: Usuario = Depends(require_roles(["CLIENT"])),
    service: PedidoService = Depends(get_pedido_service),
):
    """Crear un pedido para el cliente autenticado."""
    try:
        return service.crear_pedido(data, current_user)
    except ValueError as e:
        _handle_service_error(e)


@router.patch("/{pedido_id}/estado", response_model=PedidoRead)
def avanzar_estado(
    pedido_id: PedidoId,
    data: PedidoEstadoBody,
    current_user: Usuario = Depends(require_roles(["ADMIN", "PEDIDOS"])),
    service: PedidoService = Depends(get_pedido_service),
):
    """Avanzar estado de un pedido según la máquina de estados."""
    try:
        return service.avanzar_estado(
            pedido_id=pedido_id,
            estado_nuevo=data.estado_codigo,
            usuario=current_user,
            motivo=data.motivo,
        )
    except (ValueError, PermissionError) as e:
        _handle_service_error(e)


@router.patch("/{pedido_id}/cancelar", response_model=PedidoRead)
def cancelar_pedido(
    pedido_id: PedidoId,
    data: PedidoCancelarBody = PedidoCancelar(),
    current_user: Usuario = Depends(require_roles(["CLIENT"])),
    service: PedidoService = Depends(get_pedido_service),
):
    """Cancelar un pedido propio si está PENDIENTE o CONFIRMADO."""
    try:
        return service.cancelar_pedido(
            pedido_id=pedido_id,
            usuario=current_user,
            motivo=data.motivo,
        )
    except (ValueError, PermissionError) as e:
        _handle_service_error(e)
