"""
Modelos Pydantic — Nota y endpoints IA
========================================
Define los schemas para el CRUD de notas y para los endpoints
de chat, búsqueda y contexto que consumen los agentes de IA.
"""

from datetime import datetime
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


# ─── Modelos de nota ──────────────────────────────────────────────────────────

class NotaCrear(BaseModel):
    """Schema para crear una nota nueva."""

    titulo: str = Field(..., min_length=3, max_length=200)
    contenido: str = Field(..., min_length=1)
    etiquetas: List[str] = Field(default_factory=list, description="Palabras clave de la nota")


class NotaActualizar(BaseModel):
    """Schema para actualización parcial (PATCH).

    Todos los campos son Optional — el cliente envía solo lo que quiere cambiar.
    """

    titulo: Optional[str] = Field(None, min_length=3, max_length=200)
    contenido: Optional[str] = Field(None, min_length=1)
    etiquetas: Optional[List[str]] = None


class NotaDB(BaseModel):
    """Representación completa de una nota en el almacén."""

    id: int
    titulo: str
    contenido: str
    etiquetas: List[str]
    usuario_id: int
    fecha_creacion: datetime
    fecha_actualizacion: datetime

    model_config = {"from_attributes": True}


# ─── Modelos de endpoints IA ─────────────────────────────────────────────────

class MensajeChat(BaseModel):
    """Entrada para POST /api/chat."""

    contenido: str = Field(..., min_length=1, description="Mensaje del usuario")
    session_id: Optional[str] = Field(
        None,
        description="ID de sesión. Si es null, se crea una sesión nueva automáticamente.",
    )
    contexto: Optional[dict] = Field(
        None,
        description="Datos extra para el agente (filtros, preferencias, metadata).",
    )


class RespuestaChat(BaseModel):
    """Respuesta de POST /api/chat."""

    session_id: str
    respuesta: str
    tokens_usados: int
    num_mensajes_historial: int
    timestamp: str


class ResultadoBusqueda(BaseModel):
    """Un resultado de GET /api/search."""

    id: int
    titulo: str
    fragmento: str = Field(..., description="Primeros 150 caracteres del contenido")
    score_relevancia: float = Field(..., ge=0.0, le=1.0)
    etiquetas: List[str]
    nota_id: int


# ─── Response wrappers genéricos ─────────────────────────────────────────────

class RespuestaOk(BaseModel, Generic[T]):
    """Wrapper estándar para respuestas exitosas."""

    ok: bool = True
    data: T
    mensaje: Optional[str] = None


class RespuestaError(BaseModel):
    """Wrapper estándar para respuestas de error."""

    ok: bool = False
    error: str
    codigo: int
    detalle: Optional[str] = None
