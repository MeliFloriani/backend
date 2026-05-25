from datetime import datetime
from typing import Iterable, Optional

from app.core.security import hash_password
from app.models import Usuario
from app.schemas.usuario import (
    UsuarioCreate,
    UsuarioRead,
    UsuarioUpdate,
)
from app.uow import UnitOfWork


ALLOWED_ROLE_CODES = {"ADMIN", "STOCK", "PEDIDOS", "CLIENT"}


class UsuarioNotFoundError(ValueError):
    pass


class UsuarioConflictError(ValueError):
    pass


class UsuarioValidationError(ValueError):
    pass


class UsuarioService:
    """Service layer for admin user management."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        if uow.usuarios is None or uow.roles is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.usuarios = uow.usuarios
        self.roles = uow.roles

    def _to_read(self, usuario: Usuario) -> UsuarioRead:
        return UsuarioRead(
            id=usuario.id,
            nombre=usuario.nombre,
            apellido=usuario.apellido,
            email=usuario.email,
            celular=usuario.celular,
            roles=self.usuarios.get_role_codes(usuario.id),
            activo=usuario.deleted_at is None,
            created_at=usuario.created_at,
            updated_at=usuario.updated_at,
            deleted_at=usuario.deleted_at,
        )

    def _normalize_roles(self, roles: Optional[Iterable[str]]) -> list[str]:
        if roles is None:
            return ["CLIENT"]

        normalized_roles = []
        seen = set()
        for role in roles:
            codigo = role.upper().strip()
            if not codigo or codigo in seen:
                continue
            if codigo not in ALLOWED_ROLE_CODES:
                raise UsuarioNotFoundError(f"Rol {codigo} no existe")
            if not self.roles.get_by_codigo(codigo):
                raise UsuarioNotFoundError(f"Rol {codigo} no existe")
            normalized_roles.append(codigo)
            seen.add(codigo)

        if not normalized_roles:
            raise UsuarioValidationError("Debe asignarse al menos un rol")

        return normalized_roles

    def _ensure_email_available(
        self,
        email: str,
        usuario_id: Optional[int] = None,
    ) -> str:
        normalized_email = email.lower()
        existing = self.usuarios.get_by_email(normalized_email, include_deleted=True)
        if existing and existing.id != usuario_id:
            raise UsuarioConflictError("Ya existe un usuario con ese email")
        return normalized_email

    def _ensure_can_remove_admin_role(
        self,
        usuario_id: int,
        current_roles: Optional[set[str]] = None,
        next_roles: Optional[set[str]] = None,
    ) -> None:
        # Evita que una eliminación o degradación deje al sistema sin ADMIN activo.
        current = current_roles or set(self.usuarios.get_role_codes(usuario_id))
        next_role_set = next_roles or set()
        if "ADMIN" in current and "ADMIN" not in next_role_set:
            if self.usuarios.count_active_admins() <= 1:
                raise UsuarioConflictError(
                    "No se puede dejar el sistema sin un ADMIN activo"
                )

    def listar(
        self,
        skip: int = 0,
        limit: int = 50,
        rol_filter: Optional[str] = None,
        search: Optional[str] = None,
    ) -> tuple[list[UsuarioRead], int]:
        normalized_role = rol_filter.upper().strip() if rol_filter else None
        if normalized_role:
            self._normalize_roles([normalized_role])

        usuarios, total = self.usuarios.list_admin_panel(
            skip=skip,
            limit=limit,
            rol_filter=normalized_role,
            search=search,
            include_deleted=False,
        )
        return [self._to_read(usuario) for usuario in usuarios], total

    def obtener(self, usuario_id: int) -> UsuarioRead:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")
        return self._to_read(usuario)

    def crear(self, data: UsuarioCreate, asignado_por_id: Optional[int] = None) -> UsuarioRead:
        roles = self._normalize_roles(data.roles)
        email = self._ensure_email_available(data.email)

        usuario = Usuario(
            nombre=data.nombre,
            apellido=data.apellido,
            email=email,
            celular=data.celular,
            password_hash=hash_password(data.password),
        )
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)

        for role in roles:
            self.usuarios.assign_role(usuario.id, role, asignado_por_id=asignado_por_id)

        self.session.flush()
        self.session.refresh(usuario)
        return self._to_read(usuario)


    def actualizar(self, usuario_id: int, data: UsuarioUpdate) -> UsuarioRead:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")

        if data.nombre is not None:
            usuario.nombre = data.nombre
        if data.apellido is not None:
            usuario.apellido = data.apellido
        if data.email is not None:
            usuario.email = self._ensure_email_available(data.email, usuario_id=usuario_id)
        if data.celular is not None:
            usuario.celular = data.celular
        if data.password is not None:
            usuario.password_hash = hash_password(data.password)
        if data.roles is not None:
            self.reemplazar_roles(usuario_id, data.roles)

        usuario.updated_at = datetime.utcnow()
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)
        return self._to_read(usuario)

    def eliminar(self, usuario_id: int) -> None:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")

        self._ensure_can_remove_admin_role(usuario_id)
        usuario.deleted_at = datetime.utcnow()
        usuario.updated_at = datetime.utcnow()
        self.usuarios.add(usuario)
        self.session.flush()

    def reemplazar_roles(
        self,
        usuario_id: int,
        roles: Iterable[str],
        asignado_por_id: Optional[int] = None,
    ) -> UsuarioRead:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")

        normalized_roles = self._normalize_roles(roles)
        current_roles = set(self.usuarios.get_role_codes(usuario_id))
        next_roles = set(normalized_roles)
        self._ensure_can_remove_admin_role(
            usuario_id,
            current_roles=current_roles,
            next_roles=next_roles,
        )

        self.usuarios.clear_roles(usuario_id)
        self.session.flush()
        for role in normalized_roles:
            self.usuarios.assign_role(usuario_id, role, asignado_por_id=asignado_por_id)

        usuario.updated_at = datetime.utcnow()
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)
        return self._to_read(usuario)

    def asignar_rol(
        self,
        usuario_id: int,
        rol_codigo: str,
        asignado_por_id: Optional[int] = None,
    ) -> UsuarioRead:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")

        role = self._normalize_roles([rol_codigo])[0]
        self.usuarios.assign_role(usuario_id, role, asignado_por_id=asignado_por_id)
        usuario.updated_at = datetime.utcnow()
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)
        return self._to_read(usuario)

    def quitar_rol(self, usuario_id: int, rol_codigo: str) -> UsuarioRead:
        usuario = self.usuarios.get_active(usuario_id)
        if not usuario:
            raise UsuarioNotFoundError("Usuario no encontrado")

        role = self._normalize_roles([rol_codigo])[0]
        current_roles = set(self.usuarios.get_role_codes(usuario_id))
        if role not in current_roles:
            raise UsuarioNotFoundError("Rol no asignado al usuario")
        next_roles = current_roles - {role}
        if not next_roles:
            raise UsuarioConflictError("El usuario debe conservar al menos un rol")
        self._ensure_can_remove_admin_role(
            usuario_id,
            current_roles=current_roles,
            next_roles=next_roles,
        )

        self.usuarios.remove_role(usuario_id, role)
        usuario.updated_at = datetime.utcnow()
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)
        return self._to_read(usuario)
