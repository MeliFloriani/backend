from typing import TYPE_CHECKING, List, Optional

from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from app.models.usuario_rol import UsuarioRol


class Rol(SQLModel, table=True):
    """Catálogo semántico de roles del sistema."""

    __tablename__ = "rol"

    codigo: str = Field(max_length=20, primary_key=True)
    nombre: str = Field(max_length=50, unique=True)
    descripcion: Optional[str] = None

    usuarios_asignados: List["UsuarioRol"] = Relationship(
        back_populates="rol",
    )
