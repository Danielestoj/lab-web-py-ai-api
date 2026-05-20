"""
Router de notas
================
CRUD completo de notas, protegido con JWT.

Todas las rutas requieren autenticación — el usuario solo puede
ver y modificar sus propias notas (aislamiento por usuario_id).
"""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from auth.jwt import obtener_usuario_actual
from models.nota import NotaActualizar, NotaCrear, NotaDB, RespuestaOk
from models.usuario import UsuarioDB
from services.nota_service import nota_service

router = APIRouter(prefix="/notas", tags=["Notas"])

# Tipo anotado reutilizable en todos los endpoints del router
UsuarioActual = Annotated[UsuarioDB, Depends(obtener_usuario_actual)]


# ─── GET /notas ───────────────────────────────────────────────────────────────

@router.get(
    "/",
    response_model=RespuestaOk[List[NotaDB]],
    summary="Listar notas del usuario autenticado",
)
def listar_notas(
    usuario: UsuarioActual,
    buscar: Optional[str] = Query(None, min_length=1, description="Filtrar por texto en título, contenido o etiquetas"),
) -> RespuestaOk:
    """Lista todas las notas del usuario autenticado.

    Si se proporciona `buscar`, filtra por texto en título, contenido y etiquetas.
    """
    notas = nota_service.listar(usuario.id, buscar)
    mensaje = f"{len(notas)} nota(s)"
    if buscar:
        mensaje += f" que contienen '{buscar}'"
    return RespuestaOk(data=notas, mensaje=mensaje)


# ─── GET /notas/{id} ──────────────────────────────────────────────────────────

@router.get(
    "/{nota_id}",
    response_model=RespuestaOk[NotaDB],
    summary="Obtener una nota por ID",
)
def obtener_nota(nota_id: int, usuario: UsuarioActual) -> RespuestaOk:
    """Devuelve el detalle de una nota.

    Devuelve 404 si la nota no existe O si no pertenece al usuario autenticado.
    Esto evita enumerar IDs de notas de otros usuarios.
    """
    try:
        nota = nota_service.obtener(nota_id, usuario.id)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Nota con id={nota_id} no encontrada",
        )
    return RespuestaOk(data=nota)


# ─── POST /notas ──────────────────────────────────────────────────────────────

@router.post(
    "/",
    response_model=RespuestaOk[NotaDB],
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva nota",
)
def crear_nota(datos: NotaCrear, usuario: UsuarioActual) -> RespuestaOk:
    """Crea una nueva nota para el usuario autenticado."""
    nota = nota_service.crear(datos, usuario.id)
    return RespuestaOk(
        data=nota,
        mensaje=f"Nota '{nota.titulo}' creada con id={nota.id}",
    )


# ─── PUT /notas/{id} ──────────────────────────────────────────────────────────

@router.put(
    "/{nota_id}",
    response_model=RespuestaOk[NotaDB],
    summary="Reemplazar una nota completamente (PUT)",
)
def reemplazar_nota(nota_id: int, datos: NotaCrear, usuario: UsuarioActual) -> RespuestaOk:
    """Reemplaza todos los campos de una nota.

    PUT = reemplazo total. Usa PATCH si solo quieres cambiar algunos campos.
    """
    try:
        nota = nota_service.reemplazar(nota_id, datos, usuario.id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Nota {nota_id} no encontrada")
    return RespuestaOk(data=nota, mensaje="Nota reemplazada correctamente")


# ─── PATCH /notas/{id} ────────────────────────────────────────────────────────

@router.patch(
    "/{nota_id}",
    response_model=RespuestaOk[NotaDB],
    summary="Actualizar campos específicos de una nota (PATCH)",
)
def actualizar_nota(nota_id: int, cambios: NotaActualizar, usuario: UsuarioActual) -> RespuestaOk:
    """Actualiza solo los campos enviados en el body.

    PATCH = actualización parcial. El cliente puede enviar solo titulo, solo contenido,
    solo etiquetas, o cualquier combinación. El resto permanece sin cambios.
    """
    try:
        nota = nota_service.actualizar(nota_id, cambios, usuario.id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Nota {nota_id} no encontrada")
    return RespuestaOk(data=nota, mensaje="Nota actualizada correctamente")


# ─── DELETE /notas/{id} ───────────────────────────────────────────────────────

@router.delete(
    "/{nota_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una nota",
)
def eliminar_nota(nota_id: int, usuario: UsuarioActual) -> None:
    """Elimina una nota del usuario autenticado.

    204 No Content — estándar REST para DELETE exitoso. Sin body en la respuesta.
    """
    try:
        nota_service.eliminar(nota_id, usuario.id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Nota {nota_id} no encontrada")
