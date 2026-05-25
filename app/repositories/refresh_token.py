from datetime import datetime
from typing import Optional

from sqlmodel import Session, select

from app.models import RefreshToken
from app.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    """Repositorio de refresh tokens."""

    def __init__(self, session: Session):
        super().__init__(session, RefreshToken)

    def get_valid_by_hash(self, token_hash: str) -> Optional[RefreshToken]:
        now = datetime.utcnow()
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at == None,
            RefreshToken.expires_at > now,
        )
        return self.session.exec(statement).first()

    def revoke(self, refresh_token: RefreshToken) -> RefreshToken:
        refresh_token.revoked_at = datetime.utcnow()
        self.add(refresh_token)
        return refresh_token
