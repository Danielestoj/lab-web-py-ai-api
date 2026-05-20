# main.py

from fastapi import FastAPI
import uvicorn

from config import settings
from routers import auth as auth_router
from routers import notas as notas_router
from routers import ia as ia_router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="API de Notas",
    description=(
        "API de notas con autenticación JWT y endpoints IA-ready.\n\n"
        "## Flujo de uso\n"
        "1. `POST /auth/registro` — crear cuenta\n"
        "2. `POST /auth/login` — obtener JWT\n"
        "3. Clic en 🔒 **Authorize** → pegar el token\n"
        "4. `POST /notas` — crear notas\n"
        "5. `POST /api/chat` — chatear con el asistente\n"
        "6. `GET /api/search` — buscar en tus notas\n"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ─── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────────────────────────

app.include_router(auth_router.router)
app.include_router(notas_router.router)
app.include_router(ia_router.router)

# ─── Rutas generales ──────────────────────────────────────────────────────────

@app.get("/", tags=["General"])
def raiz() -> dict:
    return {
        "nombre": settings.APP_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "endpoints": {
            "auth": "/auth/registro | /auth/login | /auth/perfil",
            "notas": "/notas (GET, POST) | /notas/{id} (GET, PUT, PATCH, DELETE)",
            "ia": "/api/chat | /api/search | /api/context | /api/chat/history/{id}",
        },
    }


@app.get("/health", tags=["General"])
def health_check() -> dict:
    return {"status": "ok", "version": settings.VERSION}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
