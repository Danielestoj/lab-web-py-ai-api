"""
Modelos Pydantic — Usuario
===========================
Define los schemas para registro, login, respuesta pública y almacenamiento.

Patrón de separación de modelos:
  UsuarioCrear  → lo que el cliente envía al registrarse (include password)
  UsuarioLogin  → lo que el cliente envía al hacer login
  UsuarioPublico → lo que la API devuelve (NUNCA incluye password_hash)
  UsuarioDB     → lo que se almacena internamente (include password_hash)
  TokenRespuesta → respuesta del login/registro con el JWT

Este patrón evita filtrar datos sensibles accidentalmente.
Equivale al patrón DTO (Data Transfer Object) de NestJS.
"""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


# ─── Modelos de entrada (lo que envía el cliente) ────────────────────────────

class UsuarioCrear(BaseModel):
    """Schema para registro de nuevo usuario."""

    email: str = Field(..., description="Email único del usuario")
    password: str = Field(..., min_length=8, description="Contraseña (mínimo 8 caracteres)")
    nombre: str = Field(..., min_length=2, max_length=100)
    rol: Literal["usuario", "admin"] = Field(
        default="usuario",
        description="Rol del usuario. 'admin' tiene acceso a rutas protegidas.",
    )


class UsuarioLogin(BaseModel):
    """Schema para inicio de sesión."""

    email: str
    password: str


# ─── Modelos de salida (lo que devuelve la API) ──────────────────────────────

class UsuarioPublico(BaseModel):
    """Datos del usuario seguros para exponer en la API.

    Nunca incluye password_hash ni datos sensibles internos.
    """

    id: int
    email: str
    nombre: str
    rol: str
    fecha_registro: datetime

    model_config = {"from_attributes": True}


# ─── Modelo de almacenamiento interno ─────────────────────────────────────────

class UsuarioDB(UsuarioPublico):
    """Representación completa del usuario en el almacén interno.

    Extiende UsuarioPublico añadiendo password_hash.
    Al serializar con model_dump(), password_hash se incluye por defecto;
    usar model_dump(exclude={"password_hash"}) para respuestas públicas.
    """

    password_hash: str


# ─── Respuesta de autenticación ───────────────────────────────────────────────

class TokenRespuesta(BaseModel):
    """Respuesta del login y registro con el JWT."""

    access_token: str
    token_type: str = "bearer"
    expira_en_segundos: int = 3600  # 1 hora por defecto
    usuario: UsuarioPublico
