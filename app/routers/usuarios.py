from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status

from app.core.auth import require_roles
from app.models import Usuario
from app.schemas.usuario import (
    UsuarioCreate,
    UsuarioRead,
    UsuarioRoleAssign,
    UsuarioRolesUpdate,
    UsuariosListResponse,
    UsuarioUpdate,
)
from app.services.usuario import (
    UsuarioConflictError,
    UsuarioNotFoundError,
    UsuarioService,
    UsuarioValidationError,
)
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/usuarios", tags=["Usuarios"])

Skip = Annotated[int, Query(ge=0, description="Registros a omitir")]
Limit = Annotated[int, Query(ge=1, le=100, description="Cantidad máxima de registros")]
UsuarioId = Annotated[int, Path(ge=1, description="ID del usuario")]
RolCodigo = Annotated[str, Path(min_length=1, max_length=20, description="Código de rol")]


def get_usuario_service(uow: UnitOfWork = Depends(get_uow)) -> UsuarioService:
    return UsuarioService(uow)


def _map_usuario_error(error: ValueError) -> HTTPException:
    if isinstance(error, UsuarioNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    if isinstance(error, UsuarioConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    if isinstance(error, UsuarioValidationError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get("", response_model=UsuariosListResponse)
def listar_usuarios(
    skip: Skip = 0,
    limit: Limit = 50,
    rol_filter: Optional[str] = Query(default=None, max_length=20),
    search: Optional[str] = Query(default=None, max_length=120),
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Listar usuarios activos con paginación y filtro opcional por rol."""
    try:
        items, total = service.listar(
            skip=skip,
            limit=limit,
            rol_filter=rol_filter,
            search=search,
        )
        return UsuariosListResponse(items=items, total=total)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.get("/{usuario_id}", response_model=UsuarioRead)
def obtener_usuario(
    usuario_id: UsuarioId,
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Obtener detalle de un usuario activo."""
    try:
        return service.obtener(usuario_id)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.post("", response_model=UsuarioRead, status_code=status.HTTP_201_CREATED)
def crear_usuario(
    data: UsuarioCreate,
    admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Crear un usuario desde el panel administrativo."""
    try:
        return service.crear(data, asignado_por_id=admin.id)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.put("/{usuario_id}", response_model=UsuarioRead)
def actualizar_usuario(
    usuario_id: UsuarioId,
    data: UsuarioUpdate,
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Actualizar datos básicos y, opcionalmente, roles/password de un usuario."""
    try:
        return service.actualizar(usuario_id, data)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.patch("/{usuario_id}", response_model=UsuarioRead)
def actualizar_usuario_patch(
    usuario_id: UsuarioId,
    data: UsuarioUpdate,
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Alias PATCH para actualización parcial de usuario."""
    try:
        return service.actualizar(usuario_id, data)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(
    usuario_id: UsuarioId,
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Eliminar usuario mediante soft delete."""
    try:
        service.eliminar(usuario_id)
    except ValueError as e:
        raise _map_usuario_error(e)


@router.patch("/{usuario_id}/roles", response_model=UsuarioRead)
def reemplazar_roles(
    usuario_id: UsuarioId,
    data: UsuarioRolesUpdate,
    admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Reemplazar todos los roles del usuario."""
    try:
        return service.reemplazar_roles(
            usuario_id,
            data.roles,
            asignado_por_id=admin.id,
        )
    except ValueError as e:
        raise _map_usuario_error(e)


@router.post("/{usuario_id}/roles", response_model=UsuarioRead)
def asignar_rol(
    usuario_id: UsuarioId,
    data: UsuarioRoleAssign,
    admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Asignar un rol existente a un usuario sin duplicarlo."""
    try:
        return service.asignar_rol(
            usuario_id,
            data.rol_codigo,
            asignado_por_id=admin.id,
        )
    except ValueError as e:
        raise _map_usuario_error(e)


@router.delete("/{usuario_id}/roles/{rol_codigo}", response_model=UsuarioRead)
def quitar_rol(
    usuario_id: UsuarioId,
    rol_codigo: RolCodigo,
    _admin: Usuario = Depends(require_roles(["ADMIN"])),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Quitar un rol asignado a un usuario."""
    try:
        return service.quitar_rol(usuario_id, rol_codigo)
    except ValueError as e:
        raise _map_usuario_error(e)
