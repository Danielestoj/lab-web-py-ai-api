"""
Configuración de la aplicación
================================
Lee variables de entorno desde .env usando pydantic-settings.
Un único objeto `settings` se importa en toda la aplicación.

Equivale a:
  Node: require('dotenv').config(); process.env.PORT
  Python: settings.PORT  (con validación de tipos automática)
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración global de la API.

    pydantic-settings lee automáticamente desde .env y valida los tipos.
    Si una variable obligatoria no existe, lanza ValidationError al arrancar.
    """

    # ── Aplicación ──────────────────────────────────────────────────────────
    APP_NAME: str = "Notas IA API"
    VERSION: str = "1.0.0"
    DEBUG: bool = False

    # ── Servidor ─────────────────────────────────────────────────────────────
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # ── JWT ──────────────────────────────────────────────────────────────────
    # Field(min_length=32) garantiza que la clave sea suficientemente larga
    SECRET_KEY: str = Field(
        default="clave-de-desarrollo-cambiar-en-produccion-32chars!!",
        min_length=32,
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── CORS ─────────────────────────────────────────────────────────────────
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",          # leer desde .env si existe
        env_file_encoding="utf-8",
        case_sensitive=True,      # SECRET_KEY ≠ secret_key
        extra="ignore",           # ignorar variables extra del .env
    )


# Singleton — importado por todos los módulos de la app
settings = Settings()
