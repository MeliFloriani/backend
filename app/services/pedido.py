from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from app.models import DetallePedido, HistorialEstadoPedido, Pedido, Usuario
from app.schemas.pedido import PedidoCreate
from app.uow import UnitOfWork


ESTADO_INICIAL = "PENDIENTE"
ESTADO_CANCELADO = "CANCELADO"
TRANSICIONES_VALIDAS = {
    "PENDIENTE": {"CONFIRMADO", "CANCELADO"},
    "CONFIRMADO": {"EN_PREP", "CANCELADO"},
    "EN_PREP": {"EN_CAMINO", "CANCELADO"},
    "EN_CAMINO": {"ENTREGADO"},
    "ENTREGADO": set(),
    "CANCELADO": set(),
}
ESTADOS_CANCELABLES_CLIENTE = {"PENDIENTE", "CONFIRMADO"}


class PedidoService:
    """Service layer for pedidos with UoW-managed transactions."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        if (
            uow.pedidos is None
            or uow.detalles_pedido is None
            or uow.estados_pedido is None
            or uow.formas_pago is None
            or uow.historial_estados_pedido is None
            or uow.productos is None
            or uow.direcciones_entrega is None
            or uow.usuarios is None
        ):
            raise RuntimeError("UnitOfWork repositories are not initialized.")

        self.pedidos = uow.pedidos
        self.detalles = uow.detalles_pedido
        self.estados = uow.estados_pedido
        self.formas_pago = uow.formas_pago
        self.historial = uow.historial_estados_pedido
        self.productos = uow.productos
        self.direcciones = uow.direcciones_entrega
        self.usuarios = uow.usuarios

    def _roles(self, usuario: Usuario) -> set[str]:
        return set(self.usuarios.get_role_codes(usuario.id))

    def _puede_gestionar_pedidos(self, usuario: Usuario) -> bool:
        return not self._roles(usuario).isdisjoint({"ADMIN", "PEDIDOS"})

    def _validar_estado_catalogo(self, codigo: str) -> str:
        codigo = codigo.upper()
        if not self.estados.get_by_codigo(codigo):
            raise ValueError(f"Estado de pedido no configurado: {codigo}")
        return codigo

    def _validar_forma_pago(self, codigo: str) -> str:
        codigo = codigo.upper()
        forma_pago = self.formas_pago.get_by_codigo(codigo)
        if not forma_pago:
            raise ValueError(f"Forma de pago no encontrada: {codigo}")
        if not forma_pago.habilitado:
            raise ValueError(f"Forma de pago no habilitada: {codigo}")
        return codigo

    def _registrar_historial(
        self,
        pedido: Pedido,
        estado_anterior: Optional[str],
        estado_nuevo: str,
        usuario: Usuario,
        motivo: Optional[str] = None,
    ) -> None:
        # El historial es append-only para conservar trazabilidad completa de cada transición.
        self.historial.add(
            HistorialEstadoPedido(
                pedido_id=pedido.id,
                estado_anterior_codigo=estado_anterior,
                estado_nuevo_codigo=estado_nuevo,
                usuario_id=usuario.id,
                motivo=motivo,
            )
        )

    def _build_response(self, pedido: Pedido) -> Dict[str, Any]:
        usuario = self.usuarios.get_active(pedido.usuario_id)
        direccion = (
            self.direcciones.get(pedido.direccion_id)
            if pedido.direccion_id is not None
            else None
        )
        forma_pago = self.formas_pago.get_by_codigo(pedido.forma_pago_codigo)
        estado_actual = self.estados.get_by_codigo(pedido.estado_codigo)

        return {
            "id": pedido.id,
            "usuario_id": pedido.usuario_id,
            "usuario": usuario,
            "direccion_id": pedido.direccion_id,
            "direccion_entrega": direccion,
            "forma_pago_codigo": pedido.forma_pago_codigo,
            "forma_pago": forma_pago,
            "estado_codigo": pedido.estado_codigo,
            "estado_actual": estado_actual,
            "subtotal": pedido.subtotal,
            "descuento": pedido.descuento,
            "costo_envio": pedido.costo_envio,
            "total": pedido.total,
            "notas": pedido.notas,
            "created_at": pedido.created_at,
            "updated_at": pedido.updated_at,
            "detalles": self.detalles.list_by_pedido(pedido.id),
            "historial": self.historial.list_by_pedido(pedido.id),
        }

    def _cantidades_por_producto(self, data: PedidoCreate) -> Dict[int, int]:
        cantidades: Dict[int, int] = {}
        for detalle in data.detalles:
            cantidades[detalle.producto_id] = (
                cantidades.get(detalle.producto_id, 0) + detalle.cantidad
            )
        return cantidades

    def _cantidades_por_detalles(
        self,
        detalles: List[DetallePedido],
    ) -> Dict[int, int]:
        cantidades: Dict[int, int] = {}
        for detalle in detalles:
            cantidades[detalle.producto_id] = (
                cantidades.get(detalle.producto_id, 0) + detalle.cantidad
            )
        return cantidades

    def _reponer_stock_pedido(self, pedido: Pedido) -> None:
        detalles = self.detalles.list_by_pedido(pedido.id)
        cantidades_por_producto = self._cantidades_por_detalles(detalles)
        if not cantidades_por_producto:
            return

        producto_ids = sorted(cantidades_por_producto)
        # SELECT FOR UPDATE protege el stock dentro del mismo UoW para evitar sobreventa concurrente.
        productos_bloqueados = self.productos.list_by_ids_for_update(producto_ids)
        productos_por_id = {producto.id: producto for producto in productos_bloqueados}

        for producto_id, cantidad_total in cantidades_por_producto.items():
            producto = productos_por_id.get(producto_id)
            if not producto:
                raise ValueError(f"Producto no encontrado: {producto_id}")

            producto.stock_cantidad += cantidad_total
            producto.updated_at = datetime.utcnow()
            if producto.deleted_at is None and producto.stock_cantidad > 0:
                producto.disponible = True
            self.productos.add(producto)

    def crear_pedido(self, data: PedidoCreate, usuario: Usuario) -> Dict[str, Any]:
        """Create a pedido, immutable details and stock movements atomically."""
        estado_codigo = self._validar_estado_catalogo(ESTADO_INICIAL)
        forma_pago_codigo = self._validar_forma_pago(data.forma_pago_codigo)

        if data.direccion_id is not None:
            direccion = self.direcciones.get_owned_active(data.direccion_id, usuario.id)
            if not direccion:
                raise ValueError("Dirección de entrega no encontrada")

        cantidades_por_producto = self._cantidades_por_producto(data)
        producto_ids = sorted(cantidades_por_producto)
        productos_bloqueados = self.productos.list_by_ids_for_update(producto_ids)
        productos_por_id = {producto.id: producto for producto in productos_bloqueados}

        for producto_id in producto_ids:
            producto = productos_por_id.get(producto_id)
            if not producto or producto.deleted_at:
                raise ValueError(f"Producto no encontrado: {producto_id}")
            if not producto.disponible:
                raise ValueError(f"Producto no disponible: {producto.nombre}")
            if producto.stock_cantidad <= 0:
                raise ValueError(f"Stock insuficiente para producto: {producto.nombre}")

            cantidad_total = cantidades_por_producto[producto_id]
            if producto.stock_cantidad < cantidad_total:
                raise ValueError(f"Stock insuficiente para producto: {producto.nombre}")

        detalles: list[DetallePedido] = []
        subtotal = Decimal("0.00")
        for detalle_data in data.detalles:
            producto = productos_por_id[detalle_data.producto_id]
            precio = Decimal(str(producto.precio_base)).quantize(Decimal("0.01"))
            detalle_subtotal = (precio * detalle_data.cantidad).quantize(Decimal("0.01"))
            subtotal += detalle_subtotal
            # El detalle guarda snapshot de nombre/precio para que cambios futuros del catálogo no alteren pedidos históricos.
            detalles.append(
                DetallePedido(
                    producto_id=producto.id,
                    cantidad=detalle_data.cantidad,
                    precio_unitario=precio,
                    nombre_producto=producto.nombre,
                    subtotal=detalle_subtotal,
                )
            )

        subtotal = subtotal.quantize(Decimal("0.01"))
        descuento = Decimal("0.00")
        costo_envio = Decimal("0.00") if data.direccion_id is None else Decimal("50.00")
        total = (subtotal - descuento + costo_envio).quantize(Decimal("0.01"))

        pedido = Pedido(
            usuario_id=usuario.id,
            direccion_id=data.direccion_id,
            forma_pago_codigo=forma_pago_codigo,
            estado_codigo=estado_codigo,
            subtotal=subtotal,
            descuento=descuento,
            costo_envio=costo_envio,
            total=total,
            notas=data.notas,
        )
        self.pedidos.add(pedido)
        self.session.flush()
        self.session.refresh(pedido)

        for detalle in detalles:
            detalle.pedido_id = pedido.id
            self.detalles.add(detalle)

        for producto_id, cantidad_total in cantidades_por_producto.items():
            producto = productos_por_id[producto_id]
            nuevo_stock = producto.stock_cantidad - cantidad_total
            if nuevo_stock < 0:
                raise ValueError(f"Stock insuficiente para producto: {producto.nombre}")

            producto.stock_cantidad = nuevo_stock
            producto.updated_at = datetime.utcnow()
            if nuevo_stock == 0:
                producto.disponible = False
            self.productos.add(producto)

        self._registrar_historial(
            pedido=pedido,
            estado_anterior=None,
            estado_nuevo=estado_codigo,
            usuario=usuario,
        )
        self.session.flush()
        return self._build_response(pedido)

    def listar_pedidos(
        self,
        usuario: Usuario,
        skip: int = 0,
        limit: int = 50,
        estado_codigo: Optional[str] = None,
        forma_pago_codigo: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        usuario_id = None if self._puede_gestionar_pedidos(usuario) else usuario.id
        pedidos = self.pedidos.list(
            skip=skip,
            limit=limit,
            usuario_id=usuario_id,
            estado_codigo=estado_codigo,
            forma_pago_codigo=forma_pago_codigo,
        )
        return [self._build_response(pedido) for pedido in pedidos]

    def obtener_pedido(self, pedido_id: int, usuario: Usuario) -> Dict[str, Any]:
        pedido = self.pedidos.get_active(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")
        if pedido.usuario_id != usuario.id and not self._puede_gestionar_pedidos(usuario):
            raise PermissionError("No tenés permisos para ver este pedido")
        return self._build_response(pedido)

    def avanzar_estado(
        self,
        pedido_id: int,
        estado_nuevo: str,
        usuario: Usuario,
        motivo: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self._puede_gestionar_pedidos(usuario):
            raise PermissionError("No tenés permisos para avanzar pedidos")

        pedido = self.pedidos.get_active(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")

        estado_anterior = pedido.estado_codigo
        estado_nuevo = self._validar_estado_catalogo(estado_nuevo)
        if estado_nuevo == estado_anterior:
            if estado_nuevo == ESTADO_CANCELADO:
                raise ValueError("Pedido ya cancelado")
            return self._build_response(pedido)

        permitidos = TRANSICIONES_VALIDAS.get(estado_anterior, set())
        if estado_nuevo not in permitidos:
            raise ValueError(
                f"Transición de estado inválida: {estado_anterior} -> {estado_nuevo}"
            )
        if estado_nuevo == ESTADO_CANCELADO and not motivo:
            raise ValueError("El motivo es obligatorio para cancelar un pedido")

        if estado_nuevo == ESTADO_CANCELADO:
            self._reponer_stock_pedido(pedido)

        pedido.estado_codigo = estado_nuevo
        pedido.updated_at = datetime.utcnow()
        self.pedidos.add(pedido)
        self._registrar_historial(pedido, estado_anterior, estado_nuevo, usuario, motivo)
        self.session.flush()
        self.session.refresh(pedido)
        return self._build_response(pedido)

    def cancelar_pedido(
        self,
        pedido_id: int,
        usuario: Usuario,
        motivo: Optional[str] = None,
    ) -> Dict[str, Any]:
        pedido = self.pedidos.get_active(pedido_id)
        if not pedido:
            raise ValueError("Pedido no encontrado")
        if pedido.usuario_id != usuario.id:
            raise PermissionError("No tenés permisos para cancelar este pedido")
        if pedido.estado_codigo not in ESTADOS_CANCELABLES_CLIENTE:
            raise ValueError("Sólo se puede cancelar un pedido pendiente o confirmado")

        estado_anterior = pedido.estado_codigo
        self._reponer_stock_pedido(pedido)
        pedido.estado_codigo = self._validar_estado_catalogo(ESTADO_CANCELADO)
        pedido.updated_at = datetime.utcnow()
        self.pedidos.add(pedido)
        self._registrar_historial(
            pedido,
            estado_anterior=estado_anterior,
            estado_nuevo=ESTADO_CANCELADO,
            usuario=usuario,
            motivo=motivo,
        )
        self.session.flush()
        self.session.refresh(pedido)
        return self._build_response(pedido)
