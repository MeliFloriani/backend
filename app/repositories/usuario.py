from datetime import datetime
from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlmodel import Session, col, select

from app.models import Rol, Usuario, UsuarioRol
from app.repositories.base import BaseRepository


class UsuarioRepository(BaseRepository[Usuario]):
    """Repositorio específico de usuarios."""

    def __init__(self, session: Session):
        super().__init__(session, Usuario)

    def get_by_email(self, email: str, include_deleted: bool = False) -> Optional[Usuario]:
        statement = select(Usuario).where(Usuario.email == email.lower())
        if not include_deleted:
            statement = statement.where(Usuario.deleted_at == None)
        return self.session.exec(statement).first()

    def get_active(self, usuario_id: int) -> Optional[Usuario]:
        usuario = self.get(usuario_id)
        if usuario and usuario.deleted_at:
            return None
        return usuario

    def list_admin_panel(
        self,
        skip: int = 0,
        limit: int = 50,
        rol_filter: Optional[str] = None,
        search: Optional[str] = None,
        include_deleted: bool = False,
    ) -> Tuple[List[Usuario], int]:
        """Listar usuarios para panel admin con filtros y total."""
        statement = select(Usuario)
        count_statement = select(func.count(col(Usuario.id)))

        filters = []
        if not include_deleted:
            filters.append(Usuario.deleted_at == None)

        if search:
            normalized = f"%{search.strip().lower()}%"
            filters.append(
                (func.lower(Usuario.email).like(normalized))
                | (func.lower(Usuario.nombre).like(normalized))
                | (func.lower(Usuario.apellido).like(normalized))
            )

        if rol_filter:
            normalized_role = rol_filter.upper()
            statement = statement.join(
                UsuarioRol,
                UsuarioRol.usuario_id == Usuario.id,
            ).where(UsuarioRol.rol_codigo == normalized_role)
            count_statement = count_statement.join(
                UsuarioRol,
                UsuarioRol.usuario_id == Usuario.id,
            ).where(UsuarioRol.rol_codigo == normalized_role)

        for condition in filters:
            statement = statement.where(condition)
            count_statement = count_statement.where(condition)

        total = self.session.exec(count_statement).one()
        usuarios = self.session.exec(
            statement.order_by(Usuario.id).offset(skip).limit(limit)
        ).all()
        return list(usuarios), int(total)

    def get_role_codes(self, usuario_id: int) -> List[str]:
        now = datetime.utcnow()
        statement = select(UsuarioRol.rol_codigo).where(
            UsuarioRol.usuario_id == usuario_id,
            (UsuarioRol.expires_at == None) | (UsuarioRol.expires_at > now),
        )
        return list(self.session.exec(statement).all())

    def assign_role(
        self,
        usuario_id: int,
        rol_codigo: str,
        asignado_por_id: Optional[int] = None,
    ) -> UsuarioRol:
        link = UsuarioRol(
            usuario_id=usuario_id,
            rol_codigo=rol_codigo,
            asignado_por_id=asignado_por_id,
        )
        self.session.merge(link)
        return link

    def remove_role(self, usuario_id: int, rol_codigo: str) -> bool:
        link = self.session.get(UsuarioRol, (usuario_id, rol_codigo.upper()))
        if not link:
            return False
        self.session.delete(link)
        return True

    def clear_roles(self, usuario_id: int) -> None:
        statement = select(UsuarioRol).where(UsuarioRol.usuario_id == usuario_id)
        for link in self.session.exec(statement).all():
            self.session.delete(link)

    def count_active_admins(self) -> int:
        statement = (
            select(func.count(col(Usuario.id)))
            .join(UsuarioRol, UsuarioRol.usuario_id == Usuario.id)
            .where(
                Usuario.deleted_at == None,
                UsuarioRol.rol_codigo == "ADMIN",
            )
        )
        return int(self.session.exec(statement).one())


class RolRepository(BaseRepository[Rol]):
    """Repositorio del catálogo de roles."""

    def __init__(self, session: Session):
        super().__init__(session, Rol)

    def get_by_codigo(self, codigo: str) -> Optional[Rol]:
        return self.session.get(Rol, codigo.upper())

    def list(self, skip: int = 0, limit: int = 50) -> List[Rol]:
        statement = select(Rol).offset(skip).limit(limit).order_by(Rol.codigo)
        return list(self.session.exec(statement).all())
