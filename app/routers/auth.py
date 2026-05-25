from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.auth import get_current_user
from app.core.security import ACCESS_TOKEN_COOKIE_NAME, get_access_token_max_age_seconds
from app.models import Usuario
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    UserResponse,
)
from app.services.auth import AuthService
from app.uow import UnitOfWork, get_uow


router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


def get_auth_service(uow: UnitOfWork = Depends(get_uow)) -> AuthService:
    return AuthService(uow)


def _set_access_token_cookie(response: Response, token: str) -> None:
    # El access token queda fuera de JavaScript para reducir exposición ante XSS.
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=get_access_token_max_age_seconds(),
        path="/",
    )


def _delete_access_token_cookie(response: Response) -> None:
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        path="/",
        samesite="lax",
        secure=False,
    )


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    data: RegisterRequest,
    service: AuthService = Depends(get_auth_service),
):
    """Registrar un usuario cliente."""
    try:
        return service.register(data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=UserResponse)
def login(
    data: LoginRequest,
    response: Response,
    service: AuthService = Depends(get_auth_service),
):
    """Iniciar sesión con email/password y guardar JWT en cookie httpOnly."""
    try:
        usuario = service.authenticate(data.email, data.password)
        access_token = service.issue_access_token(usuario)
        _set_access_token_cookie(response, access_token)
        return service.me(usuario)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )


@router.post("/refresh")
def refresh(
    data: RefreshRequest,
    response: Response,
    service: AuthService = Depends(get_auth_service),
):
    """Renovar la sesión y actualizar la cookie sin exponer tokens en JSON."""
    try:
        token_response = service.refresh(data.refresh_token)
        _set_access_token_cookie(response, token_response.access_token)
        return {"message": "Sesión renovada"}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/logout")
def logout(response: Response):
    """Cerrar sesión eliminando la cookie httpOnly del access token."""
    _delete_access_token_cookie(response)
    return {"message": "Sesión cerrada"}


@router.get("/me", response_model=UserResponse)
def me(
    current_user: Usuario = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
):
    """Obtener el usuario autenticado desde la cookie."""
    # /auth/me es la fuente para rehidratar la sesión al refrescar la SPA.
    return service.me(current_user)
