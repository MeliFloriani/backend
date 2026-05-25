import logging

from app.core.config import settings
from app.core.database import create_db_and_tables
from app.core.security import hash_password
from app.models import EstadoPedido, FormaPago, Rol, Usuario
from app.uow import UnitOfWork


logger = logging.getLogger(__name__)


ROLES = [
    ("ADMIN", "Administrador", "CRUD completo y asignación de roles."),
    ("STOCK", "Gestor de Stock", "Gestión de disponibilidad y stock."),
    ("PEDIDOS", "Gestor de Pedidos", "Gestión de pedidos y estados."),
    ("CLIENT", "Cliente", "Acceso a catálogo, direcciones y pedidos propios."),
]

FORMAS_PAGO = [
    ("MERCADOPAGO", "Checkout API / CardPayment SDK", True),
    ("EFECTIVO", "Efectivo", True),
    ("TRANSFERENCIA", "Transferencia bancaria", False),
]

ESTADOS_PEDIDO = [
    ("PENDIENTE", "Pendiente", 1, False),
    ("CONFIRMADO", "Confirmado", 2, False),
    ("EN_PREP", "En preparación", 3, False),
    ("EN_CAMINO", "En camino", 4, False),
    ("ENTREGADO", "Entregado", 5, True),
    ("CANCELADO", "Cancelado", 6, True),
]


def seed_roles(uow: UnitOfWork) -> None:
    if uow.roles is None:
        raise RuntimeError("UnitOfWork repositories are not initialized.")

    for codigo, nombre, descripcion in ROLES:
        rol = uow.roles.get_by_codigo(codigo)
        if rol:
            rol.nombre = nombre
            rol.descripcion = descripcion
            uow.roles.add(rol)
            continue
        uow.roles.add(Rol(codigo=codigo, nombre=nombre, descripcion=descripcion))


def seed_formas_pago(uow: UnitOfWork) -> None:
    if uow.formas_pago is None:
        raise RuntimeError("UnitOfWork repositories are not initialized.")

    for codigo, descripcion, habilitado in FORMAS_PAGO:
        forma_pago = uow.formas_pago.get_by_codigo(codigo)
        if forma_pago:
            forma_pago.descripcion = descripcion
            forma_pago.habilitado = habilitado
            uow.formas_pago.add(forma_pago)
            continue
        uow.formas_pago.add(
            FormaPago(
                codigo=codigo,
                descripcion=descripcion,
                habilitado=habilitado,
            )
        )


def seed_estados_pedido(uow: UnitOfWork) -> None:
    if uow.estados_pedido is None:
        raise RuntimeError("UnitOfWork repositories are not initialized.")

    for codigo, descripcion, orden, es_terminal in ESTADOS_PEDIDO:
        estado = uow.estados_pedido.get_by_codigo(codigo)
        if estado:
            estado.descripcion = descripcion
            estado.orden = orden
            estado.es_terminal = es_terminal
            uow.estados_pedido.add(estado)
            continue
        uow.estados_pedido.add(
            EstadoPedido(
                codigo=codigo,
                descripcion=descripcion,
                orden=orden,
                es_terminal=es_terminal,
            )
        )


def seed_admin(uow: UnitOfWork) -> None:
    if uow.usuarios is None or uow.roles is None:
        raise RuntimeError("UnitOfWork repositories are not initialized.")

    admin_email = settings.admin_email.lower()
    admin = uow.usuarios.get_by_email(admin_email, include_deleted=True)
    if not admin:
        admin = Usuario(
            nombre=settings.admin_nombre,
            apellido=settings.admin_apellido,
            email=admin_email,
            celular=None,
            password_hash=hash_password(settings.admin_password),
        )
        uow.usuarios.add(admin)
        uow.session.flush()
        uow.session.refresh(admin)

    if admin.deleted_at is not None:
        admin.deleted_at = None
        uow.usuarios.add(admin)
        uow.session.flush()

    uow.usuarios.assign_role(admin.id, "ADMIN")


def seed_all(uow: UnitOfWork) -> None:
    """Seed all required baseline data in dependency-safe order.

    The function is idempotent: each individual seed checks existing rows before
    creating/updating data, and role assignment uses a composite primary key
    merge to avoid duplicate UsuarioRol rows.
    """
    # Puede correrse varias veces: asegura roles, admin, estados y formas de pago sin duplicar filas.
    logger.info("Ejecutando seed inicial obligatorio de FoodStore.")
    seed_roles(uow)
    seed_admin(uow)
    seed_formas_pago(uow)
    seed_estados_pedido(uow)
    logger.info("Seed inicial obligatorio finalizado.")


def run_seed(create_schema: bool = True) -> None:
    if create_schema:
        create_db_and_tables()
    with UnitOfWork() as uow:
        seed_all(uow)


if __name__ == "__main__":
    run_seed()
    print("Seed completado: roles, catálogos de pedidos y usuario admin disponibles.")
