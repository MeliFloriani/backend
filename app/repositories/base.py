from typing import Generic, List, Optional, Type, TypeVar

from sqlmodel import SQLModel, Session, select


ModelType = TypeVar("ModelType", bound=SQLModel)


class BaseRepository(Generic[ModelType]):
    """Repositorio base para encapsular operaciones comunes con SQLModel."""

    def __init__(self, session: Session, model: Type[ModelType]):
        self.session = session
        self.model = model

    def get(self, entity_id: int) -> Optional[ModelType]:
        """Buscar una entidad por su ID."""
        return self.session.get(self.model, entity_id)

    def list(self, skip: int = 0, limit: int = 50) -> List[ModelType]:
        """Listar entidades con paginación básica."""
        statement = select(self.model).offset(skip).limit(limit)
        return list(self.session.exec(statement).all())

    def add(self, entity: ModelType) -> ModelType:
        """Agregar o actualizar una entidad en la sesión."""
        self.session.add(entity)
        return entity

    def delete(self, entity: ModelType) -> None:
        """Eliminar físicamente una entidad."""
        self.session.delete(entity)
