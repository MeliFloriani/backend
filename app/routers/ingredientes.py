from typing import Annotated, Optional
from fastapi import APIRouter, HTTPException, Query, Path, Depends

from app.core.auth import require_roles
from app.schemas.ingrediente import IngredienteCreate, IngredienteUpdate, IngredienteRead
from app.services.ingrediente import IngredienteService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/ingredientes", tags=["Ingredientes"])


# ==========================================
# VALIDACIONES CON ANNOTATED
# ==========================================
Paginacion = Annotated[int, Query(ge=1, le=100, description="Límite de resultados")]
Skip = Annotated[int, Query(ge=0, description="Registros a omitir")]
IngredienteId = Annotated[int, Path(ge=1, description="ID del ingrediente")]


def get_ingrediente_service(uow: UnitOfWork = Depends(get_uow)) -> IngredienteService:
    """Dependency to get ingrediente service."""
    return IngredienteService(uow)


# ==========================================
# ENDPOINTS CRUD
# ==========================================
@router.get("", response_model=list[IngredienteRead])
def listar_ingredientes(
    skip: Skip = 0,
    limit: Paginacion = 50,
    es_alergeno: Optional[bool] = Query(None, description="Filtrar por alérgeno"),
    service: IngredienteService = Depends(get_ingrediente_service),
):
    """Listar todos los ingredientes con filtros y paginación."""
    return service.listar(skip=skip, limit=limit, es_alergeno=es_alergeno)


@router.get("/{ingrediente_id}", response_model=IngredienteRead)
def get_ingrediente(
    ingrediente_id: IngredienteId,
    service: IngredienteService = Depends(get_ingrediente_service),
):
    """Obtener un ingrediente por ID."""
    ingrediente = service.obtener_por_id(ingrediente_id)
    if not ingrediente:
        raise HTTPException(status_code=404, detail="Ingrediente no encontrado")
    return ingrediente


@router.post("", response_model=IngredienteRead, status_code=201)
def create_ingrediente(
    data: IngredienteCreate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: IngredienteService = Depends(get_ingrediente_service),
):
    """Crear un nuevo ingrediente."""
    try:
        return service.crear(data)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put("/{ingrediente_id}", response_model=IngredienteRead)
def update_ingrediente(
    ingrediente_id: IngredienteId,
    data: IngredienteUpdate,
    _admin=Depends(require_roles(["ADMIN"])),
    service: IngredienteService = Depends(get_ingrediente_service),
):
    """Actualizar un ingrediente."""
    try:
        return service.actualizar(ingrediente_id, data)
    except ValueError as e:
        error_msg = str(e)
        if "no encontrado" in error_msg.lower():
            raise HTTPException(status_code=404, detail=error_msg)
        raise HTTPException(status_code=400, detail=error_msg)


@router.delete("/{ingrediente_id}", status_code=204)
def delete_ingrediente(
    ingrediente_id: IngredienteId,
    _admin=Depends(require_roles(["ADMIN"])),
    service: IngredienteService = Depends(get_ingrediente_service),
):
    """Eliminar un ingrediente."""
    try:
        service.eliminar(ingrediente_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
