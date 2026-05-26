# Backend - FastAPI + SQLModel + PostgreSQL

API REST de FoodStore. Implementa autenticación con JWT PyJWT en cookie httpOnly, catálogo, pedidos, direcciones, usuarios, roles y reglas de negocio usando una arquitectura por capas con Unit of Work, servicios y repositorios.

## Setup Local

```bash
cd backend
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env
```

Configurar `DATABASE_URL`, `SECRET_KEY` y demás variables en `.env`.

Inicializar datos base:

```bash
python app/db/seed.py
```

Levantar el servidor:

```bash
uvicorn app.main:app --reload
```

API local:

```txt
http://localhost:8000
```

Documentación interactiva:

```txt
http://localhost:8000/docs
http://localhost:8000/redoc
```

## Environment Variables

Ver `backend/.env.example`.

| Variable | Descripción |
| --- | --- |
| `DATABASE_URL` | URL de conexión PostgreSQL. |
| `SECRET_KEY` | Secreto para firmar JWT con PyJWT. Cambiar en producción. |
| `ALGORITHM` | Algoritmo JWT, por defecto `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Minutos de vida del access token en cookie httpOnly. En local: `30`. |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Días de vida del refresh token opaco persistido para el endpoint `/auth/refresh`. |
| `BCRYPT_COST` | Cost factor de passlib/bcrypt para contraseñas. Debe ser `>= 12`; si se configura menor, la API falla al iniciar. |
| `CORS_ORIGINS` | Orígenes permitidos para CORS con cookies; debe listar explícitamente admin/store, por ejemplo `http://localhost:5173`, `http://127.0.0.1:5173`, `http://localhost:5174`, `http://127.0.0.1:5174`, `http://localhost:3000`, `http://127.0.0.1:3000`. |
| `DEBUG` | Activa comportamiento de debug en desarrollo. |

## Estructura

```txt
app/
  core/           Autenticación, configuración, DB y seguridad.
  db/             Seed script y utilidades de datos iniciales.
  models/         Entidades SQLModel: Producto, Ingrediente, Pedido, Usuario, etc.
  schemas/        Modelos Pydantic/SQLModel para request/response.
  services/       Lógica de negocio. Las reglas no viven en routers.
  repositories/   Acceso a datos con BaseRepository pattern.
  routers/        Endpoints FastAPI por dominio.
  uow.py          Unit of Work para transacciones.
```

## Endpoints Documentados

> El prefijo general es `/api/v1`.

### Auth

```http
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/me
```

### Productos

```http
GET    /api/v1/productos
GET    /api/v1/productos/{id}
POST   /api/v1/productos
PUT    /api/v1/productos/{id}
DELETE /api/v1/productos/{id}
PATCH  /api/v1/productos/{id}/disponibilidad
```

### Pedidos

```http
GET   /api/v1/pedidos
GET   /api/v1/pedidos/{id}
POST  /api/v1/pedidos
PATCH /api/v1/pedidos/{id}/estado
PATCH /api/v1/pedidos/{id}/cancelar
```

### Usuarios

```http
GET    /api/v1/usuarios
GET    /api/v1/usuarios/{id}
POST   /api/v1/usuarios
PUT    /api/v1/usuarios/{id}
DELETE /api/v1/usuarios/{id}
PATCH  /api/v1/usuarios/{id}/roles
POST   /api/v1/usuarios/{id}/roles
DELETE /api/v1/usuarios/{id}/roles/{rol}
```

Los endpoints de usuarios son exclusivos para `ADMIN`. Implementan listado paginado,
filtro por rol, creación con password hasheado, actualización, asignación/quita de
roles y soft delete sin permitir eliminar o degradar al último `ADMIN` activo.

### Direcciones

```http
GET    /api/v1/direcciones-entrega
GET    /api/v1/direcciones-entrega/{id}
POST   /api/v1/direcciones-entrega
PUT    /api/v1/direcciones-entrega/{id}
DELETE /api/v1/direcciones-entrega/{id}
```

## Roles

- `ADMIN`: acceso total al sistema administrativo, usuarios, roles y catálogo.
- `STOCK`: actualiza stock y disponibilidad de productos.
- `PEDIDOS`: avanza estados de pedidos.
- `CLIENT`: opera sólo sus propios datos: direcciones y pedidos propios.

## Database

- Motor principal: PostgreSQL.
- ORM/modelado: SQLModel + SQLAlchemy.
- `SQLModel.metadata.create_all()` crea tablas en desarrollo.
- El seed inicial crea roles, usuario admin y catálogos básicos.

### Migraciones

Si el proyecto incorpora Alembic, documentar aquí el flujo exacto. En desarrollo local actual, el backend puede crear/sincronizar tablas al iniciar.

## Seed

```bash
python app/db/seed.py
```

Datos esperados:

- Roles base.
- Usuario administrador.
- Estados de pedido.
- Formas de pago.

Credenciales de prueba:

```txt
admin@foodstore.com / Admin1234!
```

## Testing

Si se agregan tests:

```bash
pytest
```

Recomendaciones:

- Fixtures para sesión de DB.
- Mocking de servicios externos.
- Tests de servicios para reglas de negocio.
- Tests de routers para permisos y status codes.

## Deployment

Notas para producción:

- Usar un `SECRET_KEY` fuerte y privado.
- Configurar `DATABASE_URL` de producción.
- Deshabilitar `DEBUG`.
- Configurar `CORS_ORIGINS` con dominios reales.
- Ejecutar seed/migraciones antes de levantar instancias.
- Servir detrás de proxy HTTPS.

- - Link del video: https://youtu.be/EG4rBA5qhPo
