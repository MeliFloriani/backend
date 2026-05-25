from typing import Annotated, Optional
from fastapi import APIRouter, HTTPException, Query, Path, Depends

from app.core.auth import require_roles
from app.schemas.producto import (
    ProductoCreate,
    ProductoUpdate,
    ProductoStockUpdate,
    ProductoRead,
    ProductoConRelaciones,
)
from app.services.producto import ProductoService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/productos", tags=["Productos"])


# ==========================================
# VALIDACIONES CON ANNOTATED
# ==========================================
Paginacion = Annotated[int, Query(ge=1, le=100, description="Límite de resultados")]
Skip = Annotated[int, Query(ge=0, description="Registros a omitir")]
ProductoId = Annotated[int, Path(ge=1, description="ID del producto")]


def get_producto_service(uow: UnitOfWork = Depends(get_uow)) -> ProductoService:
    """Dependency to get producto service."""
    return ProductoService(uow)


# ==========================================
# ENDPOINTS CRUD
# ==========================================
@router.get("", response_model=list[ProductoConRelaciones])
def listar_productos(
    skip: Skip = 0,
    limit: Paginacion = 50,
    categoria_id: Optional[int] = Query(None, description="Filtrar por categoría"),
    search: Optional[str] = Query(None, description="Buscar por nombre"),
    disponible: Optional[bool] = Query(None, description="Filtrar por disponibilidad"),
    service: ProductoService = Depends(get_producto_service),
):
    """Listar todos los productos con filtros y paginación."""
    return service.listar(
        skip=skip,
        limit=limit,
        categoria_id=categoria_id,
        search=search,
        disponible=disponible,
    )


@router.get("/{producto_id}", response_model=ProductoConRelaciones)
def get_producto(
    producto_id: ProductoId,
    service: ProductoService = Depends(get_producto_service),
):
    """Obtener un producto por ID con sus relaciones."""
    producto = service.obtener_por_id(producto_id)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.post("", response_model=ProductoConRelaciones, status_code=201)
def create_producto(
    data: ProductoCreate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: ProductoService = Depends(get_producto_service),
):
    """Crear un nuevo producto."""
    try:
        return service.crear(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{producto_id}", response_model=ProductoConRelaciones)
def update_producto(
    producto_id: ProductoId,
    data: ProductoUpdate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: ProductoService = Depends(get_producto_service),
):
    """Actualizar un producto."""
    try:
        return service.actualizar(producto_id, data)
    except ValueError as e:
        error_msg = str(e)
        if "no encontrado" in error_msg.lower():
            raise HTTPException(status_code=404, detail=error_msg)
        raise HTTPException(status_code=400, detail=error_msg)


@router.delete("/{producto_id}")
def delete_producto(
    producto_id: ProductoId,
    _admin=Depends(require_roles(["ADMIN"])),
    service: ProductoService = Depends(get_producto_service),
):
    """Eliminar un producto (soft delete)."""
    try:
        service.eliminar(producto_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    from fastapi.responses import Response
    return Response(status_code=204)


@router.patch("/{producto_id}/disponibilidad", response_model=ProductoRead)
def toggle_disponibilidad(
    producto_id: ProductoId,
    disponible: bool,
    _admin_or_stock=Depends(require_roles(["ADMIN", "STOCK"])),
    service: ProductoService = Depends(get_producto_service),
):
    """Cambiar la disponibilidad de un producto."""
    try:
        return service.cambiar_disponibilidad(producto_id, disponible)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.patch("/{producto_id}/stock", response_model=ProductoConRelaciones)
def update_stock(
    producto_id: ProductoId,
    data: ProductoStockUpdate,
    _admin_or_stock=Depends(require_roles(["ADMIN", "STOCK"])),
    service: ProductoService = Depends(get_producto_service),
):
    """Actualizar únicamente el stock de un producto."""
    try:
        return service.actualizar_stock(producto_id, data.stock_cantidad)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
