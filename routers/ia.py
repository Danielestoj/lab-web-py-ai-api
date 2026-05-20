"""
Router de endpoints IA
========================
Los 4 endpoints para que agentes de IA puedan consumir esta API:
  1. POST /api/chat — conversación con historial por sesión
  2. GET  /api/chat/history/{session_id} — recuperar historial
  3. DELETE /api/chat/history/{session_id} — limpiar sesión
  4. GET  /api/search — buscar en las notas del usuario
  5. GET  /api/context — metadatos de la API (sin autenticación)

/api/context no requiere autenticación para que el agente pueda
descubrir las capacidades de la API sin token previo.
"""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer

from auth.jwt import obtener_usuario_actual, decodificar_token, oauth2_scheme
from models.nota import MensajeChat, RespuestaChat, ResultadoBusqueda, RespuestaOk
from models.usuario import UsuarioDB
from services.ia_service import ia_service
from services.nota_service import nota_service

router = APIRouter(prefix="/api", tags=["IA"])

UsuarioActual = Annotated[UsuarioDB, Depends(obtener_usuario_actual)]


def obtener_usuario_opcional(
    token: Annotated[Optional[str], Depends(OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False))],
) -> Optional[UsuarioDB]:
    """Dependencia opcional de autenticación.

    Devuelve el usuario si hay token válido, None si no hay token.
    No lanza error si el token está ausente — solo si está presente pero es inválido.
    """
    if not token:
        return None
    try:
        from app.services.usuario_service import usuario_service
        payload = decodificar_token(token)
        email = payload.get("sub")
        if not email:
            return None
        return usuario_service.obtener_por_email(email)
    except (HTTPException, KeyError):
        return None


# ─── POST /api/chat ───────────────────────────────────────────────────────────

@router.post(
    "/chat",
    response_model=RespuestaChat,
    summary="Chat con historial de sesión",
)
def chat(mensaje: MensajeChat, usuario: UsuarioActual) -> RespuestaChat:
    """Envía un mensaje al asistente y recibe una respuesta.

    Si no se proporciona session_id, se crea una sesión nueva automáticamente.
    El historial se mantiene entre peticiones con el mismo session_id.

    Las notas del usuario se usan como contexto para generar la respuesta.
    """
    notas_usuario = nota_service.listar(usuario.id)
    return ia_service.chat(
        contenido=mensaje.contenido,
        session_id=mensaje.session_id,
        notas_usuario=notas_usuario,
        usuario_nombre=usuario.nombre,
    )


# ─── GET /api/chat/history/{session_id} ──────────────────────────────────────

@router.get(
    "/chat/history/{session_id}",
    summary="Recuperar historial de una sesión de chat",
)
def obtener_historial(
    session_id: str,
    usuario: UsuarioActual,
    limite: int = Query(default=20, ge=1, le=100, description="Últimos N mensajes"),
) -> dict:
    """Devuelve el historial de mensajes de una sesión.

    El agente puede llamar aquí para recuperar contexto de conversaciones
    anteriores antes de generar una nueva respuesta.
    """
    try:
        mensajes = ia_service.historial(session_id, limite)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "error": "Sesión de chat no encontrada",
                "session_id": session_id,
                "sugerencia": "Inicia una nueva sesión con POST /api/chat sin session_id",
                "codigo": "SESSION_NOT_FOUND",
            },
        )

    return {
        "ok": True,
        "data": {
            "session_id": session_id,
            "total_mensajes": len(mensajes),
            "mensajes": mensajes,
        },
    }


# ─── DELETE /api/chat/history/{session_id} ───────────────────────────────────

@router.delete(
    "/chat/history/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Limpiar historial de una sesión de chat",
)
def limpiar_historial(session_id: str, usuario: UsuarioActual) -> None:
    """Elimina el historial de una sesión.

    Idempotente: no lanza error si la sesión no existe.
    Después de limpiar, la próxima petición con ese session_id inicia conversación nueva.
    """
    ia_service.limpiar(session_id)


# ─── GET /api/search ──────────────────────────────────────────────────────────

@router.get(
    "/search",
    response_model=List[ResultadoBusqueda],
    summary="Buscar en las notas del usuario autenticado",
)
def buscar(
    usuario: UsuarioActual,
    q: str = Query(..., min_length=1, description="Texto a buscar"),
    limite: int = Query(default=5, ge=1, le=20),
    umbral: float = Query(default=0.1, ge=0.0, le=1.0, description="Score mínimo de relevancia [0-1]"),
) -> List[ResultadoBusqueda]:
    """Busca en las notas del usuario y devuelve resultados con score de relevancia.

    El agente puede usar este endpoint para recuperar notas relevantes
    antes de generar una respuesta (patrón RAG).

    score_relevancia [0.0 - 1.0]: cuánto coincide la nota con la búsqueda.
    Usa umbral para filtrar resultados de baja relevancia.
    """
    notas = nota_service.listar(usuario.id)
    return ia_service.buscar(q, notas, limite, umbral)


# ─── GET /api/context ─────────────────────────────────────────────────────────

@router.get(
    "/context",
    summary="Metadatos de la API para agentes (sin autenticación)",
)
def contexto_api(
    usuario: Annotated[Optional[UsuarioDB], Depends(obtener_usuario_opcional)] = None,
) -> dict:
    """Describe las capacidades de esta API.

    Un agente puede llamar aquí primero para saber qué puede hacer,
    qué endpoints existen y qué formato tienen las respuestas.

    Este endpoint NO requiere autenticación para que el agente pueda
    descubrir la API antes de tener un token.
    """
    # Si el usuario está autenticado, incluimos su número de notas
    total_notas = nota_service.total_por_usuario(usuario.id) if usuario else 0
    return ia_service.contexto(total_notas)
