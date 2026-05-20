"""
Servicio de notas
==================
Gestiona el CRUD de notas con aislamiento por usuario.

Cada operación verifica que la nota pertenece al usuario autenticado.
Esto evita que un usuario acceda a las notas de otro aunque conozca el ID.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional

from models.nota import NotaActualizar, NotaCrear, NotaDB


class NotaService:
    """Gestiona el almacén de notas en memoria."""

    def __init__(self) -> None:
        self._store: Dict[int, NotaDB] = {}
        self._next_id: int = 1

    # ─── Operaciones públicas ─────────────────────────────────────────────────

    def crear(self, datos: NotaCrear, usuario_id: int) -> NotaDB:
        """Crea una nueva nota para el usuario.

        Args:
            datos: Contenido de la nota.
            usuario_id: ID del usuario propietario.

        Returns:
            La nota creada con id y timestamps.
        """
        ahora = datetime.now(timezone.utc)
        nota = NotaDB(
            id=self._next_id,
            titulo=datos.titulo,
            contenido=datos.contenido,
            etiquetas=datos.etiquetas,
            usuario_id=usuario_id,
            fecha_creacion=ahora,
            fecha_actualizacion=ahora,
        )
        self._store[self._next_id] = nota
        self._next_id += 1
        return nota

    def listar(self, usuario_id: int, buscar: Optional[str] = None) -> List[NotaDB]:
        """Lista las notas del usuario con filtro opcional por texto.

        Args:
            usuario_id: Solo se devuelven notas de este usuario.
            buscar: Si se indica, filtra por título o contenido (case-insensitive).

        Returns:
            Lista de notas que coinciden.
        """
        notas = [n for n in self._store.values() if n.usuario_id == usuario_id]

        if buscar:
            q = buscar.lower()
            notas = [
                n for n in notas
                if q in n.titulo.lower() or q in n.contenido.lower()
                or any(q in etiq.lower() for etiq in n.etiquetas)
            ]

        return notas

    def obtener(self, nota_id: int, usuario_id: int) -> NotaDB:
        """Obtiene una nota verificando que pertenece al usuario.

        Args:
            nota_id: ID de la nota.
            usuario_id: ID del usuario que hace la petición.

        Returns:
            La nota.

        Raises:
            KeyError: Si la nota no existe O no pertenece al usuario.
        """
        nota = self._store.get(nota_id)

        # Tratar "no existe" y "no pertenece" igual para no filtrar IDs
        if nota is None or nota.usuario_id != usuario_id:
            raise KeyError(nota_id)

        return nota

    def actualizar(self, nota_id: int, cambios: NotaActualizar, usuario_id: int) -> NotaDB:
        """Actualiza solo los campos enviados por el cliente (PATCH).

        Args:
            nota_id: ID de la nota a actualizar.
            cambios: Campos a modificar (solo los que el cliente envió).
            usuario_id: ID del usuario autenticado.

        Returns:
            La nota actualizada.

        Raises:
            KeyError: Si la nota no existe o no pertenece al usuario.
        """
        existente = self.obtener(nota_id, usuario_id)  # verifica propiedad

        # exclude_unset=True → solo los campos que el cliente envió explícitamente
        campos = cambios.model_dump(exclude_unset=True)
        datos_fusionados = existente.model_dump() | campos
        datos_fusionados["fecha_actualizacion"] = datetime.now(timezone.utc)

        nota_actualizada = NotaDB(**datos_fusionados)
        self._store[nota_id] = nota_actualizada
        return nota_actualizada

    def reemplazar(self, nota_id: int, datos: NotaCrear, usuario_id: int) -> NotaDB:
        """Reemplaza completamente una nota (PUT).

        Preserva id, usuario_id y fecha_creacion. Actualiza el resto.

        Raises:
            KeyError: Si la nota no existe o no pertenece al usuario.
        """
        existente = self.obtener(nota_id, usuario_id)

        nota_nueva = NotaDB(
            id=nota_id,
            titulo=datos.titulo,
            contenido=datos.contenido,
            etiquetas=datos.etiquetas,
            usuario_id=usuario_id,
            fecha_creacion=existente.fecha_creacion,
            fecha_actualizacion=datetime.now(timezone.utc),
        )
        self._store[nota_id] = nota_nueva
        return nota_nueva

    def eliminar(self, nota_id: int, usuario_id: int) -> None:
        """Elimina una nota.

        Raises:
            KeyError: Si la nota no existe o no pertenece al usuario.
        """
        self.obtener(nota_id, usuario_id)  # verifica que existe y pertenece al usuario
        del self._store[nota_id]

    def total_por_usuario(self, usuario_id: int) -> int:
        """Número de notas de un usuario."""
        return sum(1 for n in self._store.values() if n.usuario_id == usuario_id)


nota_service = NotaService()
