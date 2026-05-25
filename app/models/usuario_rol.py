from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.rol import Rol
    from app.models.usuario import Usuario


class UsuarioRol(SQLModel, table=True):
    """Asignación N:M de roles a usuarios."""

    __tablename__ = "usuario_rol"

    usuario_id: int = Field(foreign_key="usuario.id", primary_key=True)
    rol_codigo: str = Field(foreign_key="rol.codigo", primary_key=True, max_length=20)
    asignado_por_id: Optional[int] = Field(default=None, foreign_key="usuario.id")
    expires_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    usuario: "Usuario" = Relationship(
        back_populates="roles_asignados",
        sa_relationship_kwargs={"foreign_keys": "[UsuarioRol.usuario_id]"},
    )
    rol: "Rol" = Relationship(back_populates="usuarios_asignados")
    asignado_por: Optional["Usuario"] = Relationship(
        back_populates="roles_otorgados",
        sa_relationship_kwargs={"foreign_keys": "[UsuarioRol.asignado_por_id]"},
    )
