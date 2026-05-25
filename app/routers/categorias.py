from typing import Annotated
from fastapi import APIRouter, HTTPException, Query, Path, Depends

from app.core.auth import require_roles
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate, CategoriaRead
from app.services.categoria import CategoriaService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/categorias", tags=["Categorías"])


# ==========================================
# VALIDACIONES CON ANNOTATED
# ==========================================
Paginacion = Annotated[int, Query(ge=0, le=100, description="Límite de resultados")]
Skip = Annotated[int, Query(ge=0, description="Registros a omitir")]
CategoriaId = Annotated[int, Path(ge=1, description="ID de la categoría")]


def get_categoria_service(uow: UnitOfWork = Depends(get_uow)) -> CategoriaService:
    """Dependency to get categoria service."""
    return CategoriaService(uow)


# ==========================================
# ENDPOINTS CRUD
# ==========================================
@router.get("", response_model=list[CategoriaRead])
def listar_categorias(
    skip: Skip = 0,
    limit: Paginacion = 50,
    include_deleted: bool = Query(False),
    service: CategoriaService = Depends(get_categoria_service),
):
    """Listar todas las categorías con paginación."""
    return service.listar(skip=skip, limit=limit, include_deleted=include_deleted)


@router.get("/{categoria_id}", response_model=CategoriaRead)
def get_categoria(
    categoria_id: CategoriaId,
    service: CategoriaService = Depends(get_categoria_service),
):
    """Obtener una categoría por ID."""
    categoria = service.obtener_por_id(categoria_id)
    if not categoria:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    return categoria


@router.post("", response_model=CategoriaRead, status_code=201)
def create_categoria(
    data: CategoriaCreate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: CategoriaService = Depends(get_categoria_service),
):
    """Crear una nueva categoría."""
    try:
        return service.crear(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{categoria_id}", response_model=CategoriaRead)
def update_categoria(
    categoria_id: CategoriaId,
    data: CategoriaUpdate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: CategoriaService = Depends(get_categoria_service),
):
    """Actualizar una categoría."""
    try:
        return service.actualizar(categoria_id, data)
    except ValueError as e:
        error_msg = str(e)
        if "no encontrada" in error_msg.lower():
            raise HTTPException(status_code=404, detail=error_msg)
        raise HTTPException(status_code=400, detail=error_msg)


@router.delete("/{categoria_id}", status_code=204)
def delete_categoria(
    categoria_id: CategoriaId,
    _admin=Depends(require_roles(["ADMIN"])),
    service: CategoriaService = Depends(get_categoria_service),
):
    """Eliminar una categoría (soft delete)."""
    try:
        service.eliminar(categoria_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{categoria_id}/restore", response_model=CategoriaRead)
def restore_categoria(
    categoria_id: CategoriaId,
    _admin=Depends(require_roles(["ADMIN"])),
    service: CategoriaService = Depends(get_categoria_service),
):
    """Restaurar una categoría eliminada."""
    try:
        return service.restaurar(categoria_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
