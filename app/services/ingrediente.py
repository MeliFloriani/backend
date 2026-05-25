from datetime import datetime
from typing import List, Optional

from app.models import Ingrediente
from app.schemas.ingrediente import IngredienteCreate, IngredienteUpdate
from app.uow import UnitOfWork


class IngredienteService:
    """Service for Ingrediente operations."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        repository = uow.ingredientes
        if repository is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.repository = repository

    def listar(
        self,
        skip: int = 0,
        limit: int = 50,
        es_alergeno: Optional[bool] = None,
    ) -> List[Ingrediente]:
        """List all ingredientes with pagination and filters."""
        return self.repository.list(
            skip=skip,
            limit=limit,
            es_alergeno=es_alergeno,
        )

    def obtener_por_id(self, ingrediente_id: int) -> Optional[Ingrediente]:
        """Get an ingrediente by ID."""
        return self.repository.get_active(ingrediente_id)

    def crear(self, data: IngredienteCreate) -> Ingrediente:
        """Create a new ingrediente."""
        if self.repository.get_by_name(data.nombre):
            raise ValueError("Ya existe un ingrediente con ese nombre")

        ingrediente = Ingrediente(
            nombre=data.nombre,
            descripcion=data.descripcion,
            es_alergeno=data.es_alergeno,
        )
        self.repository.add(ingrediente)
        self.session.flush()
        self.session.refresh(ingrediente)
        return ingrediente

    def actualizar(
        self,
        ingrediente_id: int,
        data: IngredienteUpdate,
    ) -> Ingrediente:
        """Update an ingrediente."""
        ingrediente = self.obtener_por_id(ingrediente_id)
        if not ingrediente:
            raise ValueError("Ingrediente no encontrado")

        if data.nombre is not None and data.nombre != ingrediente.nombre:
            if self.repository.get_by_name(data.nombre):
                raise ValueError("Ya existe un ingrediente con ese nombre")
            ingrediente.nombre = data.nombre

        if data.descripcion is not None:
            ingrediente.descripcion = data.descripcion
        if data.es_alergeno is not None:
            ingrediente.es_alergeno = data.es_alergeno

        self.repository.add(ingrediente)
        self.session.flush()
        self.session.refresh(ingrediente)
        return ingrediente

    def eliminar(self, ingrediente_id: int) -> Ingrediente:
        """Soft delete an ingrediente."""
        ingrediente = self.obtener_por_id(ingrediente_id)
        if not ingrediente:
            raise ValueError("Ingrediente no encontrado")

        ingrediente.deleted_at = datetime.utcnow()
        self.repository.add(ingrediente)
        self.session.flush()
        return ingrediente
