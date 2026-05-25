from typing import Callable

from fastapi import Cookie, Depends, HTTPException, status
import jwt

from app.core.security import ACCESS_TOKEN_COOKIE_NAME, decode_access_token
from app.models import Usuario
from app.uow import UnitOfWork, get_uow


def get_current_user(
    access_token: str | None = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE_NAME),
    uow: UnitOfWork = Depends(get_uow),
) -> Usuario:
    """Validate JWT from the httpOnly access-token cookie and load current user."""
    # La sesión se reconstruye desde la cookie httpOnly; el cliente no necesita leer ni persistir tokens.
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión requerida",
        )

    try:
        payload = decode_access_token(access_token)
        usuario_id = int(payload.get("sub"))
    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida o expirada",
        )

    if uow.usuarios is None:
        raise RuntimeError("UnitOfWork repositories are not initialized.")

    usuario = uow.usuarios.get_active(usuario_id)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado",
        )

    return usuario


def require_roles(roles: list[str]) -> Callable:
    """Create a dependency that requires at least one role."""

    required_roles = {role.upper() for role in roles}

    def dependency(
        current_user: Usuario = Depends(get_current_user),
        uow: UnitOfWork = Depends(get_uow),
    ) -> Usuario:
        if uow.usuarios is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        user_roles = set(uow.usuarios.get_role_codes(current_user.id))
        if user_roles.isdisjoint(required_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permisos suficientes",
            )
        return current_user

    return dependency
