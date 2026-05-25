from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_db_and_tables
from app.db.seed import seed_all
from app.uow import UnitOfWork

# Importar routers
from app.routers import (
    auth,
    categorias,
    direcciones_entrega,
    ingredientes,
    pedidos,
    productos,
    usuarios,
)


# Create FastAPI app
app = FastAPI(
    title="Food Store API",
    description="API para el sistema de gestión de pedidos de comida",
    version="1.0.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Registrar routers
app.include_router(auth.router)
app.include_router(categorias.router)
app.include_router(direcciones_entrega.router)
app.include_router(ingredientes.router)
app.include_router(pedidos.router)
app.include_router(productos.router)
app.include_router(usuarios.router)

# Funcion para iniciar la base de datos
@app.on_event("startup")
def on_startup():
    """Create database tables on startup."""
    create_db_and_tables()
    with UnitOfWork() as uow:
        seed_all(uow)

# Endpoint raíz para verificar que la API está funcionando
@app.get("/")
def root():
    return {"message": "Food Store API", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}
