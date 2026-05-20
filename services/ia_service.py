"""
Servicio IA
============
Gestiona el historial de chat y la búsqueda semántica sobre notas del usuario.

En producción:
  - chat() llamaría a OpenAI / Anthropic / LLM local
  - buscar() usaría búsqueda vectorial (ChromaDB, pgvector, Pinecone)
  - El historial se almacenaría en Redis o base de datos

El diseño del servicio NO cambia al sustituir las implementaciones simuladas
por las reales — los routers siguen llamando a los mismos métodos.
"""

import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from models.nota import NotaDB, RespuestaChat, ResultadoBusqueda


class IAService:
    """Gestiona chat con historial y búsqueda en notas del usuario."""

    def __init__(self) -> None:
        # {session_id: [{"rol": str, "contenido": str, "timestamp": str}]}
        self._historial: Dict[str, List[dict]] = {}

    # ─── Chat ────────────────────────────────────────────────────────────────

    def chat(
        self,
        contenido: str,
        session_id: Optional[str],
        notas_usuario: List[NotaDB],
        usuario_nombre: str,
    ) -> RespuestaChat:
        """Procesa un mensaje y genera una respuesta del asistente.

        Crea la sesión si no existe. Incluye las notas del usuario como contexto
        para la respuesta simulada.

        Args:
            contenido: Mensaje del usuario.
            session_id: ID de sesión (None → crea nueva).
            notas_usuario: Notas del usuario para enriquecer el contexto.
            usuario_nombre: Nombre del usuario autenticado.

        Returns:
            RespuestaChat con session_id, respuesta y metadata.
        """
        # Crear sesión si no existe
        sid = session_id or str(uuid.uuid4())
        if sid not in self._historial:
            self._historial[sid] = []

        ahora = datetime.now(timezone.utc).isoformat()

        # Guardar mensaje del usuario
        self._historial[sid].append({
            "rol": "usuario",
            "contenido": contenido,
            "timestamp": ahora,
        })

        # ── Generador de respuesta simulado ──────────────────────────────────
        # Sustitución en producción: llamada a LLM con self._historial[sid] como messages
        num_notas = len(notas_usuario)
        num_previos = len(self._historial[sid]) - 1

        if num_previos == 0:
            respuesta = (
                f"¡Hola, {usuario_nombre}! Soy tu asistente personal. "
                f"Tienes {num_notas} nota(s) en tu colección. "
                f"Has preguntado: '{contenido}'. "
                "Puedo ayudarte a buscar, resumir o analizar tus notas."
            )
        else:
            # Buscar notas relevantes para el contexto
            notas_relevantes = [
                n for n in notas_usuario
                if any(palabra in n.contenido.lower() for palabra in contenido.lower().split())
            ][:2]

            if notas_relevantes:
                titulos = ", ".join(f"'{n.titulo}'" for n in notas_relevantes)
                respuesta = (
                    f"[Turno {num_previos + 1}] Basándome en tus notas relacionadas ({titulos}), "
                    f"puedo ayudarte con '{contenido}'. "
                    f"Historial de sesión: {num_previos} mensajes previos."
                )
            else:
                respuesta = (
                    f"[Turno {num_previos + 1}] No encontré notas directamente relacionadas con "
                    f"'{contenido}'. Puedes crear notas sobre este tema para que pueda ayudarte mejor."
                )
        # ─────────────────────────────────────────────────────────────────────

        # Guardar respuesta del asistente
        self._historial[sid].append({
            "rol": "asistente",
            "contenido": respuesta,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

        tokens_estimados = len(contenido.split()) + len(respuesta.split())

        return RespuestaChat(
            session_id=sid,
            respuesta=respuesta,
            tokens_usados=tokens_estimados,
            num_mensajes_historial=len(self._historial[sid]),
            timestamp=ahora,
        )

    def historial(self, session_id: str, limite: int = 20) -> List[dict]:
        """Devuelve los últimos N mensajes de una sesión.

        Raises:
            KeyError: Si la sesión no existe.
        """
        if session_id not in self._historial:
            raise KeyError(session_id)
        return self._historial[session_id][-limite:]

    def limpiar(self, session_id: str) -> None:
        """Elimina el historial de una sesión (idempotente)."""
        self._historial.pop(session_id, None)

    def sesiones_activas(self) -> int:
        """Número de sesiones de chat en memoria."""
        return len(self._historial)

    # ─── Búsqueda ─────────────────────────────────────────────────────────────

    def buscar(
        self,
        query: str,
        notas: List[NotaDB],
        limite: int = 5,
        umbral: float = 0.1,
    ) -> List[ResultadoBusqueda]:
        """Busca en las notas del usuario usando score de relevancia por palabras.

        En producción: búsqueda vectorial con embeddings.
        Aquí calculamos el score como fracción de palabras del query
        que aparecen en el título, contenido o etiquetas de la nota.

        Args:
            query: Texto a buscar.
            notas: Notas del usuario donde buscar.
            limite: Máximo de resultados a devolver.
            umbral: Score mínimo para incluir un resultado.

        Returns:
            Lista de resultados ordenados por relevancia descendente.
        """
        palabras_query = set(query.lower().split())
        if not palabras_query:
            return []

        resultados = []
        for nota in notas:
            texto = f"{nota.titulo} {nota.contenido} {' '.join(nota.etiquetas)}".lower()
            palabras_coinciden = sum(1 for p in palabras_query if p in texto)
            score = palabras_coinciden / len(palabras_query)

            if score >= umbral:
                fragmento = nota.contenido[:150] + ("..." if len(nota.contenido) > 150 else "")
                resultados.append(ResultadoBusqueda(
                    id=nota.id,
                    titulo=nota.titulo,
                    fragmento=fragmento,
                    score_relevancia=round(score, 3),
                    etiquetas=nota.etiquetas,
                    nota_id=nota.id,
                ))

        resultados.sort(key=lambda r: r.score_relevancia, reverse=True)
        return resultados[:limite]

    # ─── Contexto ─────────────────────────────────────────────────────────────

    def contexto(self, total_notas_usuario: int) -> dict:
        """Describe las capacidades de la API para agentes de IA."""
        return {
            "nombre": "Notas IA API",
            "version": "1.0.0",
            "descripcion": (
                "API de gestión de notas con autenticación JWT y endpoints "
                "diseñados para ser consumidos por agentes de IA."
            ),
            "capacidades": [
                "gestion_notas_crud",
                "busqueda_en_notas",
                "chat_con_historial_por_sesion",
                "contexto_personalizado_por_usuario",
            ],
            "notas_disponibles_usuario": total_notas_usuario,
            "sesiones_chat_activas_global": self.sesiones_activas(),
            "endpoints": [
                {"metodo": "POST", "ruta": "/auth/registro", "descripcion": "Registrar usuario"},
                {"metodo": "POST", "ruta": "/auth/login", "descripcion": "Login → JWT"},
                {"metodo": "GET",  "ruta": "/notas", "descripcion": "Listar notas del usuario"},
                {"metodo": "POST", "ruta": "/notas", "descripcion": "Crear nota"},
                {"metodo": "GET",  "ruta": "/notas/{id}", "descripcion": "Detalle de nota"},
                {"metodo": "PATCH","ruta": "/notas/{id}", "descripcion": "Actualizar nota parcialmente"},
                {"metodo": "DELETE","ruta": "/notas/{id}", "descripcion": "Eliminar nota"},
                {"metodo": "POST", "ruta": "/api/chat", "descripcion": "Chat con historial"},
                {"metodo": "GET",  "ruta": "/api/chat/history/{session_id}", "descripcion": "Historial de sesión"},
                {"metodo": "DELETE","ruta": "/api/chat/history/{session_id}", "descripcion": "Limpiar sesión"},
                {"metodo": "GET",  "ruta": "/api/search", "descripcion": "Buscar en notas"},
                {"metodo": "GET",  "ruta": "/api/context", "descripcion": "Este endpoint"},
            ],
            "formato_respuesta": {
                "exito": {"ok": True, "data": "...", "mensaje": "opcional"},
                "error": {
                    "ok": False,
                    "error": "descripción legible",
                    "codigo": "HTTP_STATUS",
                    "detalle": "información adicional (opcional)",
                },
            },
        }


ia_service = IAService()
