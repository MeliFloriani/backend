from datetime import datetime, timedelta

from app.core.config import settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models import RefreshToken, Usuario
from app.schemas.auth import RegisterRequest, TokenResponse, UserResponse
from app.uow import UnitOfWork


class AuthService:
    """Service for authentication, JWT issuing and refresh token sessions."""

    def __init__(self, uow: UnitOfWork):
        self.uow = uow
        self.session = uow.session
        if uow.usuarios is None or uow.roles is None or uow.refresh_tokens is None:
            raise RuntimeError("UnitOfWork repositories are not initialized.")
        self.usuarios = uow.usuarios
        self.roles = uow.roles
        self.refresh_tokens = uow.refresh_tokens

    def _user_response(self, usuario: Usuario) -> UserResponse:
        return UserResponse(
            id=usuario.id,
            nombre=usuario.nombre,
            apellido=usuario.apellido,
            email=usuario.email,
            celular=usuario.celular,
            roles=self.usuarios.get_role_codes(usuario.id),
            created_at=usuario.created_at,
        )

    def _issue_tokens(self, usuario: Usuario) -> TokenResponse:
        roles = self.usuarios.get_role_codes(usuario.id)
        access_token = create_access_token(subject=str(usuario.id), roles=roles)
        raw_refresh_token = generate_refresh_token()
        refresh_token = RefreshToken(
            usuario_id=usuario.id,
            token_hash=hash_refresh_token(raw_refresh_token),
            expires_at=datetime.utcnow()
            + timedelta(days=settings.refresh_token_expire_days),
        )
        self.refresh_tokens.add(refresh_token)
        self.session.flush()
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
        )

    def issue_access_token(self, usuario: Usuario) -> str:
        """Issue a short-lived JWT access token for the auth cookie."""
        roles = self.usuarios.get_role_codes(usuario.id)
        return create_access_token(subject=str(usuario.id), roles=roles)

    def register(self, data: RegisterRequest) -> UserResponse:
        email = data.email.lower()
        if self.usuarios.get_by_email(email, include_deleted=True):
            raise ValueError("Ya existe un usuario con ese email")

        if not self.roles.get_by_codigo("CLIENT"):
            raise ValueError("Rol CLIENT no existe. Ejecutar seed primero.")

        usuario = Usuario(
            nombre=data.nombre,
            apellido=data.apellido,
            email=email,
            celular=data.celular,
            password_hash=hash_password(data.password),
        )
        self.usuarios.add(usuario)
        self.session.flush()
        self.session.refresh(usuario)
        self.usuarios.assign_role(usuario.id, "CLIENT")
        self.session.flush()
        return self._user_response(usuario)

    def login(self, email: str, password: str) -> TokenResponse:
        usuario = self.usuarios.get_by_email(email.lower())
        if not usuario or not verify_password(password, usuario.password_hash):
            raise ValueError("Credenciales inválidas")
        return self._issue_tokens(usuario)

    def authenticate(self, email: str, password: str) -> Usuario:
        """Validate credentials and return the authenticated active user."""
        usuario = self.usuarios.get_by_email(email.lower())
        if not usuario or not verify_password(password, usuario.password_hash):
            raise ValueError("Credenciales inválidas")
        return usuario

    def refresh(self, raw_refresh_token: str) -> TokenResponse:
        token_hash = hash_refresh_token(raw_refresh_token)
        current_refresh = self.refresh_tokens.get_valid_by_hash(token_hash)
        if not current_refresh:
            raise ValueError("Refresh token inválido o expirado")

        usuario = self.usuarios.get_active(current_refresh.usuario_id)
        if not usuario:
            raise ValueError("Usuario no encontrado")

        self.refresh_tokens.revoke(current_refresh)
        return self._issue_tokens(usuario)

    def logout(self, raw_refresh_token: str) -> None:
        token_hash = hash_refresh_token(raw_refresh_token)
        current_refresh = self.refresh_tokens.get_valid_by_hash(token_hash)
        if current_refresh:
            self.refresh_tokens.revoke(current_refresh)
            self.session.flush()

    def me(self, usuario: Usuario) -> UserResponse:
        return self._user_response(usuario)
