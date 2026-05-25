from typing import List, Optional

from sqlmodel import Session, select

from app.models import Categoria
from app.repositories.base import BaseRepository


class CategoriaRepository(BaseRepository[Categoria]):
    """Repositorio específico de categorías."""

    def __init__(self, session: Session):
        super().__init__(session, Categoria)

    def list(
        self,
        skip: int = 0,
        limit: int = 50,
        include_deleted: bool = False,
    ) -> List[Categoria]:
        statement = select(Categoria)
        if not include_deleted:
            statement = statement.where(Categoria.deleted_at == None)
        statement = statement.offset(skip).limit(limit).order_by(Categoria.nombre)
        return list(self.session.exec(statement).all())

    def get_by_name(
        self,
        nombre: str,
        include_deleted: bool = False,
    ) -> Optional[Categoria]:
        statement = select(Categoria).where(Categoria.nombre == nombre)
        if not include_deleted:
            statement = statement.where(Categoria.deleted_at == None)
        return self.session.exec(statement).first()

    def get_active(self, categoria_id: int) -> Optional[Categoria]:
        categoria = self.get(categoria_id)
        if categoria and categoria.deleted_at:
            return None
        return categoria

    def soft_delete(self, categoria: Categoria) -> Categoria:
        self.add(categoria)
        return categoria
