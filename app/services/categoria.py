from datetime import datetime
from typing import List, Optional

from app.models import Categoria
from app.schemas.categoria import CategoriaCreate, CategoriaUpdate
from app.uow import UnitOfWork


class CategoriaService:
    """Service for Categoria operations."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        repository = uow.categorias
        if repository is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.repository = repository

    def listar(
        self,
        skip: int = 0,
        limit: int = 50,
        include_deleted: bool = False,
    ) -> List[Categoria]:
        """List all categorias with pagination."""
        return self.repository.list(
            skip=skip,
            limit=limit,
            include_deleted=include_deleted,
        )

    def obtener_por_id(self, categoria_id: int) -> Optional[Categoria]:
        """Get a categoria by ID."""
        return self.repository.get_active(categoria_id)

    def crear(self, data: CategoriaCreate) -> Categoria:
        """Create a new categoria or reactivate a soft-deleted one by name."""
        if data.parent_id and not self.repository.get_active(data.parent_id):
            raise ValueError("Categoria padre no encontrada")

        existing = self.repository.get_by_name(
            data.nombre,
            include_deleted=True,
        )
        if existing and existing.deleted_at is None:
            raise ValueError("Ya existe una categoria con ese nombre")

        if existing and existing.deleted_at is not None:
            existing.descripcion = data.descripcion
            existing.parent_id = data.parent_id
            existing.imagen_url = data.imagen_url
            existing.orden_display = data.orden_display
            existing.deleted_at = None
            existing.updated_at = datetime.utcnow()
            self.repository.add(existing)
            self.session.flush()
            self.session.refresh(existing)
            return existing

        categoria = Categoria(
            nombre=data.nombre,
            descripcion=data.descripcion,
            parent_id=data.parent_id,
            imagen_url=data.imagen_url,
            orden_display=data.orden_display,
        )
        self.repository.add(categoria)
        self.session.flush()
        self.session.refresh(categoria)
        return categoria

    def actualizar(
        self,
        categoria_id: int,
        data: CategoriaUpdate,
    ) -> Categoria:
        """Update a categoria."""
        categoria = self.obtener_por_id(categoria_id)
        if not categoria:
            raise ValueError("Categoria no encontrada")

        if data.parent_id is not None:
            if data.parent_id == categoria_id:
                raise ValueError("Una categoria no puede ser su propio padre")
            if not self.repository.get_active(data.parent_id):
                raise ValueError("Categoria padre no encontrada")
            categoria.parent_id = data.parent_id

        if data.nombre is not None and data.nombre != categoria.nombre:
            existing = self.repository.get_by_name(data.nombre, include_deleted=True)
            if existing and existing.id != categoria_id:
                raise ValueError("Ya existe una categoria con ese nombre")
            categoria.nombre = data.nombre
        if data.descripcion is not None:
            categoria.descripcion = data.descripcion
        if data.imagen_url is not None:
            categoria.imagen_url = data.imagen_url
        if data.orden_display is not None:
            categoria.orden_display = data.orden_display

        categoria.updated_at = datetime.utcnow()
        self.repository.add(categoria)
        self.session.flush()
        self.session.refresh(categoria)
        return categoria

    def eliminar(self, categoria_id: int) -> Categoria:
        """Soft delete a categoria."""
        categoria = self.obtener_por_id(categoria_id)
        if not categoria:
            raise ValueError("Categoria no encontrada")

        categoria.deleted_at = datetime.utcnow()
        self.repository.soft_delete(categoria)
        return categoria

    def restaurar(self, categoria_id: int) -> Categoria:
        """Restore a deleted categoria."""
        categoria = self.repository.get(categoria_id)
        if not categoria:
            raise ValueError("Categoria no encontrada")

        categoria.deleted_at = None
        self.repository.add(categoria)
        self.session.flush()
        self.session.refresh(categoria)
        return categoria
