from typing import List, Optional

from sqlmodel import Session, select

from app.models import Ingrediente
from app.repositories.base import BaseRepository


class IngredienteRepository(BaseRepository[Ingrediente]):
    """Repositorio específico de ingredientes."""

    def __init__(self, session: Session):
        super().__init__(session, Ingrediente)

    def list(
        self,
        skip: int = 0,
        limit: int = 50,
        es_alergeno: Optional[bool] = None,
        include_deleted: bool = False,
    ) -> List[Ingrediente]:
        statement = select(Ingrediente)

        if not include_deleted:
            statement = statement.where(Ingrediente.deleted_at == None)

        if es_alergeno is not None:
            statement = statement.where(Ingrediente.es_alergeno == es_alergeno)

        statement = statement.offset(skip).limit(limit).order_by(Ingrediente.nombre)
        return list(self.session.exec(statement).all())

    def get_active(self, ingrediente_id: int) -> Optional[Ingrediente]:
        ingrediente = self.get(ingrediente_id)
        if ingrediente and ingrediente.deleted_at:
            return None
        return ingrediente

    def get_by_name(self, nombre: str) -> Optional[Ingrediente]:
        statement = select(Ingrediente).where(
            Ingrediente.nombre == nombre,
            Ingrediente.deleted_at == None,
        )
        return self.session.exec(statement).first()
