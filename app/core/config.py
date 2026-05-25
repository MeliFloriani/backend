from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/foodstore_dev"
    host: str = "0.0.0.0"
    port: int = 8000
    secret_key: str = "dev-secret-key-change-me-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    bcrypt_cost: int = 12
    admin_email: str = "admin@foodstore.com"
    admin_password: str = "Admin1234!"
    admin_nombre: str = "Admin"
    admin_apellido: str = "FoodStore"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    class Config:
        env_file = ".env"

    @field_validator("bcrypt_cost")
    @classmethod
    def validate_bcrypt_cost(cls, value: int) -> int:
        if value < 12:
            raise ValueError("BCRYPT_COST debe ser mayor o igual a 12")
        return value


settings = Settings()
