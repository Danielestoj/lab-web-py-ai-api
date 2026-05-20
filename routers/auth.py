"""
Router de autenticación
=========================
Gestiona registro y login. No requiere autenticación previa.

Equivale en Express a:
  const authRouter = express.Router()
  authRouter.post('/registro', ...)
  authRouter.post('/login', ...)
  app.use('/auth', authRouter)
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from auth.jwt import crear_token, obtener_usuario_actual, oauth2_scheme
from models.usuario import (
    TokenRespuesta,
    UsuarioCrear,
    UsuarioDB,
    UsuarioLogin,
    UsuarioPublico,
)

router = APIRouter(prefix="/auth", tags=["Autenticación"])

# Tipo anotado para rutas que requieren usuario autenticado
UsuarioActual = Annotated[UsuarioDB, Depends(obtener_usuario_actual)]


# ─── POST /auth/registro ──────────────────────────────────────────────────────

@router.post(
    "/registro",
    response_model=TokenRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo usuario",
)
def registrar(datos: UsuarioCrear) -> TokenRespuesta:
    """Crea una cuenta nueva y devuelve un JWT listo para usar.

    La contraseña se almacena como hash bcrypt — nunca en texto plano.
    """
    try:
        usuario = usuario_service.registrar(datos)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": str(exc),
                "campo": "email",
                "valor": datos.email,
                "codigo": "EMAIL_ALREADY_EXISTS",
            },
        )

    token = crear_token({"sub": usuario.email, "rol": usuario.rol})
    return TokenRespuesta(
        access_token=token,
        expira_en_segundos=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        usuario=UsuarioPublico(
            id=usuario.id,
            email=usuario.email,
            nombre=usuario.nombre,
            rol=usuario.rol,
            fecha_registro=usuario.fecha_registro,
        ),
    )


# ─── POST /auth/login ─────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenRespuesta, summary="Iniciar sesión")
def login(credenciales: UsuarioLogin) -> TokenRespuesta:
    """Verifica credenciales y devuelve un JWT.

    El cliente debe incluir el token en futuras peticiones protegidas:
        Authorization: Bearer <token>

    En Swagger: usa el botón 🔒 **Authorize** con el token obtenido aquí.
    """
    try:
        usuario = usuario_service.autenticar(credenciales.email, credenciales.password)
    except ValueError:
        # No revelar si el email existe o no — mismo mensaje para ambos casos
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = crear_token({"sub": usuario.email, "rol": usuario.rol})
    return TokenRespuesta(
        access_token=token,
        expira_en_segundos=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        usuario=UsuarioPublico(
            id=usuario.id,
            email=usuario.email,
            nombre=usuario.nombre,
            rol=usuario.rol,
            fecha_registro=usuario.fecha_registro,
        ),
    )


# ─── GET /auth/perfil ─────────────────────────────────────────────────────────

@router.get("/perfil", response_model=UsuarioPublico, summary="Ver perfil del usuario autenticado")
def ver_perfil(usuario: UsuarioActual) -> UsuarioPublico:
    """Devuelve los datos del usuario autenticado.

    Requiere un JWT válido. FastAPI extrae y valida el token automáticamente.
    """
    return UsuarioPublico(
        id=usuario.id,
        email=usuario.email,
        nombre=usuario.nombre,
        rol=usuario.rol,
        fecha_registro=usuario.fecha_registro,
    )
