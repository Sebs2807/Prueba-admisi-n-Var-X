# 🎮 API REST de Rankings - Prueba de admisión VAR-X

API RESTful desarrollada en Python/Django para gestionar listas tipo ranking con reordenamiento automático de posiciones.

## 📋 Características

✅ **CRUD completo** para listas y juegos  
✅ **Reordenamiento automático** al insertar/eliminar  
✅ **Sin huecos en posiciones** (consecutivas desde 1)  
✅ **Persistencia en PostgreSQL**  
✅ **Importación masiva** (CSV/JSON)  
✅ **Dockerizado** con docker-compose  
✅ **Documentación** con Django REST Framework

## 🚀 Ejecución

Puedes ejecutar el proyecto de dos formas: usando **Docker** (recomendado) o **Manualmente**.

### Opción 1: Docker (Recomendado)

1. **Configurar variables de entorno**:
   Crear el archivo de variables de entorno teniendo en cuenta el ejemplo dado:
   ```bash
   cp .env.example .env
   ```
   Edita el archivo `.env` y asegúrate de que las credenciales coincidan con las de `docker-compose.yml`:
   ```env
   DB_HOST=db
   DB_USER=varx_user
   DB_PASSWORD=supersecret
   DB_NAME=varx_db
   ```

2. **Iniciar servicios**:
   ```bash
   docker-compose up --build
   ```
   La API estará disponible en `http://localhost:8000`.

### Opción 2: Ejecución Manual

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configurar base de datos**:
   - Asegúrate de tener PostgreSQL corriendo.
   - Crea una base de datos y usuario.
   - Configura el archivo `.env` con tus credenciales locales (usa `localhost` como DB_HOST).

3. **Ejecutar migraciones y servidor**:
   ```bash
   python manage.py migrate
   python manage.py runserver
   ```
   La API estará disponible en `http://localhost:8000`.


## 🔧 Configuración

Crear archivo `.env` en la raíz del proyecto:

```env
SECRET_KEY=tu-secret-key-aqui
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_ENGINE=django.db.backends.postgresql
DB_NAME=varxdb
DB_USER=varxuser
DB_PASSWORD=varxpass
DB_HOST=localhost
DB_PORT=5432
DB_SSLMODE=prefer
```

## 📡 Endpoints de la API

### Listas

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/lists/` | Listar todas las listas |
| `POST` | `/api/lists/` | Crear una lista nueva |
| `GET` | `/api/lists/{id}/` | Obtener detalle de lista (incluye juegos) |
| `PUT` | `/api/lists/{id}/` | Actualizar lista completa |
| `PATCH` | `/api/lists/{id}/` | Actualizar lista parcial |
| `DELETE` | `/api/lists/{id}/` | Eliminar lista |

### Juegos

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/games/` | Listar todos los juegos |
| `GET` | `/api/games/?list_id={id}` | Filtrar juegos por lista |
| `POST` | `/api/games/` | Crear un juego |
| `GET` | `/api/games/{id}/` | Obtener detalle de juego |
| `PUT` | `/api/games/{id}/` | Actualizar juego |
| `DELETE` | `/api/games/{id}/` | Eliminar juego |
| `POST` | `/api/games/bulk_import/` | Importación masiva |

## 🎯 Reglas de Negocio

### 1. Inserción con reordenamiento
Al insertar un juego en una posición ocupada, todos los juegos con `posición >= nueva_posición` se desplazan +1.

**Ejemplo:**
```
Antes:  [1: JuegoA, 2: JuegoB, 3: JuegoC]
Insertar "JuegoX" en posición 2
Después: [1: GameA, 2: GameX, 3: GameB, 4: GameC]
```

### 2. Eliminación cierra huecos
Al eliminar un juego, todos los juegos con `posición > posición_eliminada` se desplazan -1.

**Ejemplo:**
```
Antes:  [1: GameA, 2: GameB, 3: GameC]
Eliminar GameB (posición 2)
Después: [1: GameA, 2: GameC]
```

### 3. Sin huecos
Las posiciones siempre son consecutivas iniciando desde 1.

## 📝 Ejemplos de Uso

### Crear una lista

```bash
curl -X POST http://localhost:8000/api/lists/ \
  -H "Content-Type: application/json" \
  -d '{"name": "Lista"}'
```

### Crear un juego

```bash
curl -X POST http://localhost:8000/api/games/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Juego",
    "position": 1,
    "list": 1
  }'
```

### Importación masiva (JSON)

```bash
curl -X POST http://localhost:8000/api/games/bulk_import/ \
  -H "Content-Type: application/json" \
  -d '{
    "data": [
      {"name": "Game 1", "position": 1, "list": 1},
      {"name": "Game 2", "position": 2, "list": 1}
    ]
  }'
```

### Importación masiva (CSV)

```bash
curl -X POST http://localhost:8000/api/games/bulk_import/ \
  -F "file=@games.csv"
```

**Formato CSV esperado:**
```csv
name,position,list_id
Juego1,1,1
Juego2,2,1
Juego3,3,1
```

## 🏗️ Estructura del Proyecto

```
Prueba-admisión-Var-X/
├── ranking/              # App principal
│   ├── models.py        # Modelos List y Game
│   ├── views.py         # ViewSets con lógica de reordenamiento
│   ├── serializers.py   # Serializers de DRF
│   ├── urls.py          # Rutas de la API
│   └── migrations/      # Migraciones de BD
├── varxapi/             # Configuración del proyecto
│   ├── settings.py      # Configuración Django
│   └── urls.py          # URLs principales
├── .env                 # Variables de entorno (no en git)
├── .gitignore          # Archivos ignorados
├── Dockerfile          # Imagen Docker
├── docker-compose.yml  # Orquestación de servicios
├── requirements.txt    # Dependencias Python
└── README.md           # Este archivo
```

## 🔒 Seguridad

- ✅ Variables sensibles en `.env` (no en git)
- ✅ PostgreSQL con credenciales configurables
- ✅ Usuario no-root en Docker
- ✅ `SECRET_KEY` en variables de entorno
- ✅ Debug mode configurable por entorno

## 📚 Tecnologías

- **Python 3.11+**
- **Django 4.2+**
- **Django REST Framework 3.14+**
- **PostgreSQL 15**
- **Docker & Docker Compose**

## 📄 Licencia

Este proyecto fue desarrollado como parte de una prueba técnica para VAR-X.

---
Repositorio para la prueba de admisión de Var-X
