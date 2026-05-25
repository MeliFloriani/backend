from typing import List, Optional

from sqlmodel import Session, select

from app.models import DireccionEntrega
from app.repositories.base import BaseRepository


class DireccionEntregaRepository(BaseRepository[DireccionEntrega]):
    """Repositorio de direcciones de entrega."""

    def __init__(self, session: Session):
        super().__init__(session, DireccionEntrega)

    def list_by_usuario(self, usuario_id: int) -> List[DireccionEntrega]:
        statement = (
            select(DireccionEntrega)
            .where(
                DireccionEntrega.usuario_id == usuario_id,
                DireccionEntrega.deleted_at == None,
            )
            .order_by(DireccionEntrega.es_principal.desc(), DireccionEntrega.id)
        )
        return list(self.session.exec(statement).all())

    def get_owned_active(
        self,
        direccion_id: int,
        usuario_id: int,
    ) -> Optional[DireccionEntrega]:
        statement = select(DireccionEntrega).where(
            DireccionEntrega.id == direccion_id,
            DireccionEntrega.usuario_id == usuario_id,
            DireccionEntrega.deleted_at == None,
        )
        return self.session.exec(statement).first()

    def unset_principal(self, usuario_id: int) -> None:
        for direccion in self.list_by_usuario(usuario_id):
            if direccion.es_principal:
                direccion.es_principal = False
                self.add(direccion)
