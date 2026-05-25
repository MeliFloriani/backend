from typing import List, Optional, Sequence

from sqlmodel import Session, delete, select

from app.models import Producto, ProductoCategoria, ProductoIngrediente
from app.repositories.base import BaseRepository


class ProductoRepository(BaseRepository[Producto]):
    """Repositorio específico de productos y sus relaciones."""

    def __init__(self, session: Session):
        super().__init__(session, Producto)

    def list(
        self,
        skip: int = 0,
        limit: int = 50,
        categoria_id: Optional[int] = None,
        search: Optional[str] = None,
        disponible: Optional[bool] = None,
    ) -> List[Producto]:
        statement = select(Producto).where(Producto.deleted_at == None)

        if categoria_id is not None:
            statement = statement.join(
                ProductoCategoria,
                Producto.id == ProductoCategoria.producto_id,
            ).where(ProductoCategoria.categoria_id == categoria_id)

        if disponible is not None:
            statement = statement.where(Producto.disponible == disponible)

        if search:
            statement = statement.where(Producto.nombre.ilike(f"%{search}%"))

        statement = statement.offset(skip).limit(limit).order_by(Producto.nombre)
        return list(self.session.exec(statement).all())

    def get_active(self, producto_id: int) -> Optional[Producto]:
        producto = self.get(producto_id)
        if producto and producto.deleted_at:
            return None
        return producto

    def list_by_ids_for_update(self, producto_ids: Sequence[int]) -> List[Producto]:
        """Load productos by ID using SELECT FOR UPDATE for stock mutations.

        The caller should pass a stable/sorted sequence to reduce deadlock risk
        when multiple concurrent orders touch the same products.
        """
        if not producto_ids:
            return []

        statement = (
            select(Producto)
            .where(Producto.id.in_(producto_ids))
            .order_by(Producto.id)
            .with_for_update()
        )
        return list(self.session.exec(statement).all())

    def get_categoria_links(self, producto_id: int) -> List[ProductoCategoria]:
        statement = select(ProductoCategoria).where(
            ProductoCategoria.producto_id == producto_id
        )
        return list(self.session.exec(statement).all())

    def get_ingrediente_links(self, producto_id: int) -> List[ProductoIngrediente]:
        statement = select(ProductoIngrediente).where(
            ProductoIngrediente.producto_id == producto_id
        )
        return list(self.session.exec(statement).all())

    def replace_categoria_links(
        self,
        producto_id: int,
        categoria_ids: List[int],
    ) -> None:
        self.session.exec(
            delete(ProductoCategoria).where(ProductoCategoria.producto_id == producto_id)
        )
        for categoria_id in categoria_ids:
            self.add_categoria_link(
                ProductoCategoria(
                    producto_id=producto_id,
                    categoria_id=categoria_id,
                    es_principal=categoria_id == categoria_ids[0],
                )
            )

    def replace_ingrediente_links(
        self,
        producto_id: int,
        ingrediente_ids: List[int],
    ) -> None:
        self.session.exec(
            delete(ProductoIngrediente).where(
                ProductoIngrediente.producto_id == producto_id
            )
        )
        for ingrediente_id in ingrediente_ids:
            self.add_ingrediente_link(
                ProductoIngrediente(
                    producto_id=producto_id,
                    ingrediente_id=ingrediente_id,
                )
            )

    def add_categoria_link(self, link: ProductoCategoria) -> ProductoCategoria:
        self.session.add(link)
        return link

    def add_ingrediente_link(self, link: ProductoIngrediente) -> ProductoIngrediente:
        self.session.add(link)
        return link
