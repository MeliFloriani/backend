from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.auth import get_current_user
from app.models import Usuario
from app.schemas.direccion_entrega import (
    DireccionEntregaCreate,
    DireccionEntregaRead,
    DireccionEntregaUpdate,
)
from app.services.direccion_entrega import DireccionEntregaService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/direcciones-entrega", tags=["Direcciones"])

DireccionId = Annotated[int, Path(ge=1, description="ID de la dirección")]


def get_direccion_service(
    uow: UnitOfWork = Depends(get_uow),
) -> DireccionEntregaService:
    return DireccionEntregaService(uow)


@router.get("", response_model=list[DireccionEntregaRead])
def listar_direcciones(
    current_user: Usuario = Depends(get_current_user),
    service: DireccionEntregaService = Depends(get_direccion_service),
):
    """Listar direcciones propias."""
    return service.listar_propias(current_user)


@router.get("/{direccion_id}", response_model=DireccionEntregaRead)
def get_direccion(
    direccion_id: DireccionId,
    current_user: Usuario = Depends(get_current_user),
    service: DireccionEntregaService = Depends(get_direccion_service),
):
    """Obtener una dirección propia."""
    try:
        return service.obtener_propia(direccion_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("", response_model=DireccionEntregaRead, status_code=201)
def create_direccion(
    data: DireccionEntregaCreate,
    current_user: Usuario = Depends(get_current_user),
    service: DireccionEntregaService = Depends(get_direccion_service),
):
    """Crear una dirección propia."""
    return service.crear(data, current_user)


@router.put("/{direccion_id}", response_model=DireccionEntregaRead)
def update_direccion(
    direccion_id: DireccionId,
    data: DireccionEntregaUpdate,
    current_user: Usuario = Depends(get_current_user),
    service: DireccionEntregaService = Depends(get_direccion_service),
):
    """Actualizar una dirección propia."""
    try:
        return service.actualizar(direccion_id, data, current_user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/{direccion_id}", status_code=204)
def delete_direccion(
    direccion_id: DireccionId,
    current_user: Usuario = Depends(get_current_user),
    service: DireccionEntregaService = Depends(get_direccion_service),
):
    """Eliminar una dirección propia mediante soft delete."""
    try:
        service.eliminar(direccion_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
