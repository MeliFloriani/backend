from datetime import datetime
from typing import Any, Dict, List, Optional

from app.models import Producto, ProductoCategoria, ProductoIngrediente
from app.schemas.producto import ProductoCreate, ProductoUpdate
from app.uow import UnitOfWork


class ProductoService:
    """Service for Producto operations."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        repository = uow.productos
        categoria_repository = uow.categorias
        ingrediente_repository = uow.ingredientes
        if repository is None or categoria_repository is None or ingrediente_repository is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.repository = repository
        self.categoria_repository = categoria_repository
        self.ingrediente_repository = ingrediente_repository

    def _validar_relaciones(
        self,
        categoria_ids: Optional[List[int]] = None,
        ingrediente_ids: Optional[List[int]] = None,
    ) -> None:
        """Validate that related categorias and ingredientes exist."""
        if categoria_ids is not None:
            for categoria_id in categoria_ids:
                if not self.categoria_repository.get_active(categoria_id):
                    raise ValueError(f"Categoría no encontrada: {categoria_id}")

        if ingrediente_ids is not None:
            for ingrediente_id in ingrediente_ids:
                if not self.ingrediente_repository.get_active(ingrediente_id):
                    raise ValueError(f"Ingrediente no encontrado: {ingrediente_id}")

    def _build_producto_response(self, producto: Producto) -> Dict[str, Any]:
        """Build producto response with relationships."""
        categorias = self.repository.get_categoria_links(producto.id)
        categoria_ids = [pc.categoria_id for pc in categorias]

        ingrediente_relaciones = self.repository.get_ingrediente_links(producto.id)
        ingredientes_data = []
        for relacion in ingrediente_relaciones:
            ingrediente = self.ingrediente_repository.get(relacion.ingrediente_id)
            if ingrediente:
                ingredientes_data.append(
                    {
                        "id": ingrediente.id,
                        "nombre": ingrediente.nombre,
                        "es_alergeno": ingrediente.es_alergeno,
                        "es_removible": relacion.es_removible,
                    }
                )

        return {
            "id": producto.id,
            "nombre": producto.nombre,
            "descripcion": producto.descripcion,
            "precio_base": producto.precio_base,
            "imagenes_url": producto.imagenes_url,
            "tiempo_prep_min": producto.tiempo_prep_min,
            "stock_cantidad": producto.stock_cantidad,
            "disponible": producto.disponible,
            "created_at": producto.created_at,
            "updated_at": producto.updated_at,
            "categoria_ids": categoria_ids,
            "ingredientes": ingredientes_data,
        }

    def listar(
        self,
        skip: int = 0,
        limit: int = 50,
        categoria_id: Optional[int] = None,
        search: Optional[str] = None,
        disponible: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        """List all productos with pagination and filters."""
        productos = self.repository.list(
            skip=skip,
            limit=limit,
            categoria_id=categoria_id,
            search=search,
            disponible=disponible,
        )
        return [self._build_producto_response(producto) for producto in productos]

    def obtener_por_id(self, producto_id: int) -> Optional[Dict[str, Any]]:
        """Get a producto by ID with relationships."""
        producto = self.repository.get_active(producto_id)
        if not producto:
            return None
        return self._build_producto_response(producto)

    def crear(self, data: ProductoCreate) -> Dict[str, Any]:
        """Create a new producto."""
        self._validar_relaciones(
            categoria_ids=data.categoria_ids,
            ingrediente_ids=data.ingrediente_ids,
        )

        producto = Producto(
            nombre=data.nombre,
            descripcion=data.descripcion,
            precio_base=data.precio_base,
            imagenes_url=data.imagenes_url,
            tiempo_prep_min=data.tiempo_prep_min,
            stock_cantidad=data.stock_cantidad,
            disponible=data.disponible,
        )
        self.repository.add(producto)
        self.session.flush()
        self.session.refresh(producto)

        for categoria_id in data.categoria_ids:
            self.repository.add_categoria_link(
                ProductoCategoria(
                    producto_id=producto.id,
                    categoria_id=categoria_id,
                    es_principal=categoria_id == data.categoria_ids[0],
                )
            )

        for ingrediente_id in data.ingrediente_ids:
            self.repository.add_ingrediente_link(
                ProductoIngrediente(
                    producto_id=producto.id,
                    ingrediente_id=ingrediente_id,
                )
            )

        self.session.flush()
        return self._build_producto_response(producto)

    def actualizar(
        self,
        producto_id: int,
        data: ProductoUpdate,
    ) -> Dict[str, Any]:
        """Update a producto."""
        producto = self.repository.get_active(producto_id)
        if not producto:
            raise ValueError("Producto no encontrado")

        if data.nombre is not None:
            producto.nombre = data.nombre
        if data.descripcion is not None:
            producto.descripcion = data.descripcion
        if data.precio_base is not None:
            producto.precio_base = data.precio_base
        if data.imagenes_url is not None:
            producto.imagenes_url = data.imagenes_url
        if data.tiempo_prep_min is not None:
            producto.tiempo_prep_min = data.tiempo_prep_min
        if data.stock_cantidad is not None:
            producto.stock_cantidad = data.stock_cantidad
        if data.disponible is not None:
            producto.disponible = data.disponible

        producto.updated_at = datetime.utcnow()
        self.repository.add(producto)
        self.session.flush()

        if data.categoria_ids is not None:
            self._validar_relaciones(categoria_ids=data.categoria_ids)
            self.repository.replace_categoria_links(producto.id, data.categoria_ids)

        if data.ingrediente_ids is not None:
            self._validar_relaciones(ingrediente_ids=data.ingrediente_ids)
            self.repository.replace_ingrediente_links(producto.id, data.ingrediente_ids)

        self.session.flush()
        self.session.refresh(producto)
        return self._build_producto_response(producto)

    def eliminar(self, producto_id: int) -> None:
        """Soft delete a producto."""
        producto = self.repository.get_active(producto_id)
        if not producto:
            raise ValueError("Producto no encontrado")

        producto.deleted_at = datetime.utcnow()
        self.repository.add(producto)
        self.session.flush()

    def cambiar_disponibilidad(
        self,
        producto_id: int,
        disponible: bool,
    ) -> Producto:
        """Toggle producto availability."""
        producto = self.repository.get_active(producto_id)
        if not producto:
            raise ValueError("Producto no encontrado")

        producto.disponible = disponible
        self.repository.add(producto)
        self.session.flush()
        self.session.refresh(producto)
        return producto

    def actualizar_stock(
        self,
        producto_id: int,
        stock_cantidad: int,
    ) -> Dict[str, Any]:
        """Update only producto stock and derive availability from the new stock."""
        producto = self.repository.get_active(producto_id)
        if not producto:
            raise ValueError("Producto no encontrado")

        producto.stock_cantidad = stock_cantidad
        producto.disponible = stock_cantidad > 0
        producto.updated_at = datetime.utcnow()

        self.repository.add(producto)
        self.session.flush()
        self.session.refresh(producto)
        return self._build_producto_response(producto)
