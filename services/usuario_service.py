"""
Servicio de usuarios
======================
Gestiona el almacén de usuarios: registro, autenticación, búsqueda.

El router llama a este servicio y nunca toca el almacén directamente.
Si mañana migras a base de datos real, solo cambias este archivo.
"""

from datetime import datetime, timezone
from typing import Dict

from auth.password import hashear_password, verificar_password
from models.usuario import UsuarioDB, UsuarioCrear
from config import settings


class UsuarioService:
    """Gestiona el almacén de usuarios en memoria.

    Keyed por email (único). En producción: tabla `usuarios` en SQL.
    """

    def __init__(self) -> None:
        self._store: Dict[str, UsuarioDB] = {}
        self._next_id: int = 1
        self._crear_admin_inicial()

    def _crear_admin_inicial(self) -> None:
        """Precarga un usuario admin para pruebas."""
        admin = UsuarioDB(
            id=self._next_id,
            email="admin@demo.com",
            nombre="Admin Demo",
            rol="admin",
            fecha_registro=datetime.now(timezone.utc),
            password_hash=hashear_password("admin1234"),
        )
        self._store[admin.email] = admin
        self._next_id += 1

    # ─── Operaciones públicas ─────────────────────────────────────────────────

    def registrar(self, datos: UsuarioCrear) -> UsuarioDB:
        """Crea un usuario nuevo con contraseña hasheada.

        Args:
            datos: Datos del formulario de registro.

        Returns:
            El usuario creado.

        Raises:
            ValueError: Si el email ya está registrado.
        """
        if datos.email in self._store:
            raise ValueError(f"El email '{datos.email}' ya está registrado")

        usuario = UsuarioDB(
            id=self._next_id,
            email=datos.email,
            nombre=datos.nombre,
            rol=datos.rol,
            fecha_registro=datetime.now(timezone.utc),
            password_hash=hashear_password(datos.password),
        )
        self._store[datos.email] = usuario
        self._next_id += 1
        return usuario

    def autenticar(self, email: str, password: str) -> UsuarioDB:
        """Verifica las credenciales y devuelve el usuario.

        Args:
            email: Email del usuario.
            password: Contraseña en texto plano.

        Returns:
            El usuario autenticado.

        Raises:
            ValueError: Si las credenciales son incorrectas.
        """
        usuario = self._store.get(email)

        # Verificar ambas condiciones juntas para no revelar si el email existe
        if not usuario or not verificar_password(password, usuario.password_hash):
            raise ValueError("Email o contraseña incorrectos")

        return usuario

    def obtener_por_email(self, email: str) -> UsuarioDB:
        """Busca un usuario por email.

        Args:
            email: Email del usuario.

        Returns:
            El usuario encontrado.

        Raises:
            KeyError: Si el usuario no existe.
        """
        if email not in self._store:
            raise KeyError(email)
        return self._store[email]

    def total(self) -> int:
        """Número total de usuarios registrados."""
        return len(self._store)


# Singleton global — importado por los routers y por auth/jwt.py
usuario_service = UsuarioService()
