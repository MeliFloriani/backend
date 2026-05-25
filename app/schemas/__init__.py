# Category schemas
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.categoria import (
    CategoriaCreate,
    CategoriaUpdate,
    CategoriaRead,
)
from app.schemas.direccion_entrega import (
    DireccionEntregaCreate,
    DireccionEntregaRead,
    DireccionEntregaUpdate,
)

# Ingrediente schemas
from app.schemas.ingrediente import (
    IngredienteCreate,
    IngredienteUpdate,
    IngredienteRead,
)

# Producto schemas
from app.schemas.producto import (
    ProductoCreate,
    ProductoUpdate,
    ProductoRead,
    ProductoConRelaciones,
    CategoriaSimple,
    IngredienteSimple,
    ProductoIngredienteData,
)

__all__ = [
    # Category
    "LoginRequest",
    "LogoutRequest",
    "RefreshRequest",
    "RegisterRequest",
    "TokenResponse",
    "UserResponse",
    "CategoriaCreate",
    "CategoriaUpdate",
    "CategoriaRead",
    "DireccionEntregaCreate",
    "DireccionEntregaRead",
    "DireccionEntregaUpdate",
    # Ingrediente
    "IngredienteCreate",
    "IngredienteUpdate",
    "IngredienteRead",
    # Producto
    "ProductoCreate",
    "ProductoUpdate",
    "ProductoRead",
    "ProductoConRelaciones",
    "CategoriaSimple",
    "IngredienteSimple",
    "ProductoIngredienteData",
]
