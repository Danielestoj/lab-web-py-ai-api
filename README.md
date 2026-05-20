## Lab | API IA-ready con autenticación

Construir una API completa con autenticación JWT y los endpoints listos para ser consumidos por un agente de IA.


## Setup

```bash
# 1. Crear y activar entorno virtual
python -m venv venv

# Windows
venv/Scripts/activate
# Mac/Linux
source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
cp .env.example .env
# Edita .env y cambia SECRET_KEY por una clave segura:
# python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Lanzar la API de producción

```bash
# Desde la carpeta principal:
1. uvicorn app.main:app --reload

2. python main.py 
```

Abre en el navegador:
- **Swagger UI** → http://127.0.0.1:8000/docs
- **ReDoc** → http://127.0.0.1:8000/redoc

**Usuario admin precargado:** `admin@demo.com` / `admin1234`

---

## Flujo completo en Swagger

1. `POST /auth/registro` — crear tu cuenta
2. `POST /auth/login` — obtener JWT
3. Clic en 🔒 **Authorize** → pegar el token en el campo `bearerAuth`
4. `POST /notas` — crear algunas notas
5. `POST /api/chat` — chatear (guarda el `session_id`)
6. `POST /api/chat` con el mismo `session_id` — continuar conversación
7. `GET /api/search?q=texto` — buscar en tus notas
8. `GET /api/context` — ver metadatos de la API

---

## Endpoints

### Autenticación

| Método | Ruta | Descripción |
|--------|------|-------------|
| `POST` | `/auth/registro` | Crear cuenta → devuelve JWT |
| `POST` | `/auth/login` | Login → devuelve JWT |
| `GET` | `/auth/perfil` | Perfil del usuario autenticado 🔒 |

### Notas (requieren JWT 🔒)

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/notas` | Listar notas del usuario |
| `GET` | `/notas?buscar=texto` | Filtrar notas por texto |
| `GET` | `/notas/{id}` | Detalle de una nota |
| `POST` | `/notas` | Crear nota → 201 |
| `PUT` | `/notas/{id}` | Reemplazar nota completamente |
| `PATCH` | `/notas/{id}` | Actualizar campos específicos |
| `DELETE` | `/notas/{id}` | Eliminar nota → 204 |

### Endpoints IA 🤖

| Método | Ruta | Auth | Descripción |
|--------|------|------|-------------|
| `POST` | `/api/chat` | 🔒 | Chat con historial por sesión |
| `GET` | `/api/chat/history/{id}` | 🔒 | Historial de una sesión |
| `DELETE` | `/api/chat/history/{id}` | 🔒 | Limpiar sesión |
| `GET` | `/api/search?q=` | 🔒 | Buscar en notas del usuario |
| `GET` | `/api/context` | Libre | Metadatos de la API |

---
