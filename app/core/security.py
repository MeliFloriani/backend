from datetime import datetime, timedelta
from hashlib import sha256
from typing import Any, Dict, Optional
import secrets

import jwt
from passlib.context import CryptContext

from app.core.config import settings


# bcrypt configurable para reforzar la seguridad. 
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.bcrypt_cost,
)
ACCESS_TOKEN_COOKIE_NAME = "access_token"


def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(password, password_hash)


def create_access_token(
    subject: str,
    roles: list[str],
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a signed JWT access token."""
    # PyJWT firma el access token que luego viaja en cookie httpOnly.
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload: Dict[str, Any] = {
        "sub": subject,
        "roles": roles,
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def get_access_token_max_age_seconds() -> int:
    """Return the access token cookie lifetime in seconds."""
    return settings.access_token_expire_minutes * 60


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT access token."""
    payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    if payload.get("type") != "access":
        raise ValueError("Token inválido")
    return payload


def generate_refresh_token() -> str:
    """Generate an opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    """Hash an opaque refresh token before persistence."""
    return sha256(token.encode("utf-8")).hexdigest()
