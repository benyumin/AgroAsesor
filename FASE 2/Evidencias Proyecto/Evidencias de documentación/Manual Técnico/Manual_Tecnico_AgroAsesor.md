# Manual Técnico — AgroAsesor

Guía para instalar, desplegar y mantener AgroAsesor. El código está en
`FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación`.

## 1. Arquitectura

| Componente | Qué hace |
|---|---|
| Django (`AgroAsesor/`, `core/`) | Toda la página web: cuentas, predios, calendario, actividades, calculadoras, catálogo, reportes y administración. |
| API Flask (`backend_flask/`) | API REST de solo lectura del catálogo, documentada en `openapi.yaml`. Django la expone en `/api/v1/` con una firma interna. |
| Base de datos | Supabase (PostgreSQL) en producción; SQLite en Docker y en local. |
| Vercel | Publica Django y la API Flask como dos servicios. |
| Servicios externos | Google Maps (mapa), Google OAuth (inicio de sesión), Gmail SMTP (recuperar contraseña), pronóstico del clima. |

Organización de `core/`:

| Carpeta o archivo | Contenido |
|---|---|
| `models/` | Tablas: cuentas, predios y potreros, temporadas, actividades, catálogo, cálculos guardados. |
| `views/` | Una vista por área (predios, calendario, actividades, catálogo, reportes, etc.). |
| `forms/` | Formularios y validaciones. |
| `pdf/` | Informes PDF (reportes, cálculos, calendario, ficha de producto). |
| `management/commands/` | Comandos de consola: carga del catálogo, importación SAG, respaldos, administradores. |
| `migrations/` | Historial de la estructura de la base de datos. |
| `templates/`, `static/` | HTML, CSS y JavaScript. |
| `tests/` | Pruebas automáticas. |

## 2. Requisitos

- Docker Desktop, **o** Python 3.12 o superior.
- Git.

## 3. Instalación con Docker (recomendada)

```bash
cd "FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación"
docker compose up -d --build
```

Abre http://localhost:8000/. Al arrancar, el contenedor:

1. Respalda la base si ya existe (`backups/`, guarda los últimos 20).
2. Aplica las migraciones.
3. Borra las sesiones vencidas.
4. Carga el catálogo de `data/` si la base aún no tiene cultivos.

La base SQLite vive en el volumen `agroasesor_hugo_agroasesor_data` y sobrevive a reinicios y
reconstrucciones. **No uses `docker compose down -v`**: borra ese volumen.

| Tarea | Comando |
|---|---|
| Crear administrador | `docker exec -it agroasesor_hugo python manage.py createsuperuser` |
| Ver estado de la base | `docker exec agroasesor_hugo python manage.py estado_bd` |
| Respaldo manual | `docker exec agroasesor_hugo python manage.py respaldar_bd` |

No pongas la `DATABASE_URL` de Supabase en el `.env` de Docker: el contenedor trabajaría sobre la base de
producción (en ese caso no migra ni carga nada al arrancar, como protección).

## 4. Instalación sin Docker

```bash
cd "FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación"
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip
cp .env.example .env                              # opcional
.venv/bin/python manage.py migrate
.venv/bin/python manage.py cargar_catalogo_inicial data
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

## 5. Variables de entorno

Todas son opcionales en Docker y en local; en producción se configuran en Vercel. Lista completa en
`.env.example`.

| Variable | Sin ella |
|---|---|
| `DATABASE_URL` | se usa SQLite |
| `DJANGO_SECRET_KEY` | se usa una clave de desarrollo (obligatoria en producción) |
| `GOOGLE_MAPS_API_KEY` | se muestra el mapa de respaldo |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | no aparece «Entrar con Google» |
| `EMAIL_*` | el correo de recuperación se imprime en la consola |
| `AGROASESOR_API_URL`, `AGROASESOR_INTERNAL_SECRET` | `/api/v1/` responde 503 |

## 6. Despliegue en producción (Vercel + Supabase)

1. Cada push a `main` del repositorio de desarrollo publica una versión nueva en Vercel.
2. Vercel lee `vercel.json` y levanta dos servicios: Django y la API Flask.
3. Las variables (`DATABASE_URL` de Supabase, claves de Google y correo) están en el panel de Vercel.
4. Las migraciones nuevas se aplican sobre Supabase de forma controlada, con respaldo previo
   (Supabase → Database → Backups).

## 7. Pruebas

```bash
python manage.py test core      # Django, con DATABASE_URL apuntando a SQLite
cd backend_flask && python -m pytest -q
```

Las pruebas usan una base temporal y nunca tocan Supabase. GitHub Actions las ejecuta en cada cambio
(`.github/workflows/pruebas.yml`).

## 8. Seguridad

- Credenciales solo en variables de entorno; `.env` está fuera de Git.
- Contraseñas con el sistema de Django y límite de intentos en inicio de sesión, registro y recuperación.
- Cookies seguras y HTTPS estricto en producción (`DJANGO_DEBUG=False`).
- La API Flask es de solo lectura y solo acepta llamadas firmadas desde Django.

## 9. Problemas frecuentes

| Problema | Solución |
|---|---|
| El puerto 8000 está ocupado | Cierra el otro servidor o cambia el puerto en `docker-compose.yml`. |
| El mapa sale gris o sin Google | Falta `GOOGLE_MAPS_API_KEY`; se usa el mapa de respaldo. |
| El catálogo sale vacío | `python manage.py cargar_catalogo_inicial data --forzar`. |
| Error 400 al abrir la página publicada | Agrega el dominio a `DJANGO_ALLOWED_HOSTS`. |
