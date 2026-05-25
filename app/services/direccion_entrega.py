from datetime import datetime
from typing import List

from app.models import DireccionEntrega, Usuario
from app.schemas.direccion_entrega import (
    DireccionEntregaCreate,
    DireccionEntregaUpdate,
)
from app.uow import UnitOfWork


class DireccionEntregaService:
    """Service for user delivery addresses."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        if uow.direcciones_entrega is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.repository = uow.direcciones_entrega

    def listar_propias(self, usuario: Usuario) -> List[DireccionEntrega]:
        return self.repository.list_by_usuario(usuario.id)

    def obtener_propia(self, direccion_id: int, usuario: Usuario) -> DireccionEntrega:
        direccion = self.repository.get_owned_active(direccion_id, usuario.id)
        if not direccion:
            raise ValueError("Dirección no encontrada")
        return direccion

    def crear(self, data: DireccionEntregaCreate, usuario: Usuario) -> DireccionEntrega:
        if data.es_principal:
            self.repository.unset_principal(usuario.id)

        direccion = DireccionEntrega(usuario_id=usuario.id, **data.model_dump())
        self.repository.add(direccion)
        self.session.flush()
        self.session.refresh(direccion)
        return direccion

    def actualizar(
        self,
        direccion_id: int,
        data: DireccionEntregaUpdate,
        usuario: Usuario,
    ) -> DireccionEntrega:
        direccion = self.obtener_propia(direccion_id, usuario)
        update_data = data.model_dump(exclude_unset=True)

        if update_data.get("es_principal") is True:
            self.repository.unset_principal(usuario.id)

        for field, value in update_data.items():
            setattr(direccion, field, value)

        direccion.updated_at = datetime.utcnow()
        self.repository.add(direccion)
        self.session.flush()
        self.session.refresh(direccion)
        return direccion

    def eliminar(self, direccion_id: int, usuario: Usuario) -> None:
        direccion = self.obtener_propia(direccion_id, usuario)
        direccion.deleted_at = datetime.utcnow()
        direccion.updated_at = datetime.utcnow()
        self.repository.add(direccion)
        self.session.flush()
