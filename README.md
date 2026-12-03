# AgroAsesor

Sistema web de apoyo y gestión agrícola. El agricultor registra sus predios y potreros en un mapa,
planifica temporadas y labores en un calendario y calcula semillas e insumos. Todo el catálogo agrícola
sale de fuentes verificadas (SAG, ODEPA, INIA y etiquetas de fabricante), sin datos inventados.

Proyecto de título APT122, Ingeniería en Informática, Duoc UC.

**Página publicada:** https://agroasesor-ecru.vercel.app/

## Equipo

| Integrante |
|---|
| Benjamín Alvarado Mardones |
| Emiliano Armijo Moscoso |
| Hugo Romero Guiñez |

## Funcionalidades

- **Cuentas:** registro con correo o Google, recuperación de contraseña y rol de administrador.
- **Mis predios:** predios y potreros dibujados en Google Maps, con superficie y perímetro calculados.
- **Temporadas y calendario:** siembra, labores y cosecha por potrero, con ventanas agronómicas.
- **Actividades:** registro de labores programadas y realizadas.
- **Calculadoras:** semillas, fertilizantes y plaguicidas, con dosis según etiqueta.
- **Catálogo agrícola:** cultivos, variedades y plaguicidas autorizados por el SAG, con ficha técnica y PDF.
- **Clima:** pronóstico por predio.
- **Reportes:** resumen, cuaderno de campo, cultivos y cálculos, con exportación a CSV y PDF.
- **Administración:** estadísticas de uso y gestión del catálogo.

## Stack

| Capa | Tecnología |
|---|---|
| Aplicación web | Django 6 (Python 3.12), plantillas HTML, CSS y JavaScript |
| API de consulta | Flask (solo lectura, `backend_flask/`) |
| Base de datos | Supabase (PostgreSQL) en producción; SQLite en Docker y en local |
| Mapas | Google Maps JavaScript API (con mapa de respaldo sin clave) |
| Despliegue | Vercel |
| Pruebas | `unittest` de Django y `pytest` (Flask), automáticas con GitHub Actions |

## Estructura del repositorio

```text
FASE 1/
├── Evidencias Grupales/             formativa, guía de la fase, presentación y planilla
└── Evidencias Individuales/         autoevaluaciones y diarios de reflexión
FASE 2/
├── Evidencias Grupales/             guías, planillas de evaluación y presentación
├── Evidencias Individuales/         diarios de reflexión
└── Evidencias Proyecto/
    ├── Evidencias de documentación/
    │   ├── Requerimientos/                 visión y roles, épicas e historias de usuario, requisitos
    │   ├── Control del proyecto/           EDT, matriz de cambios, product y sprint backlog, burndown
    │   ├── Documento de Arquitectura (DAS)/
    │   ├── Manual Técnico/                 instalación, despliegue y mantención
    │   ├── Plan de Pruebas/                plan, casos de prueba y registro de defectos
    │   └── Sprint 1/ … Sprint 3/           backlog, validación y retrospectiva de cada sprint
    └── Evidencias de sistema/
        ├── Aplicación/                     código fuente (Django + API Flask)
        └── Base de datos/
FASE 3/
├── Evidencias Grupales/             presentación final y planilla de evaluación
└── Evidencias Individuales/
```

## Ejecutar la aplicación

Desde `FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación`:

```bash
docker compose up -d --build
```

Abre http://localhost:8000/. No necesita credenciales: Docker usa una base SQLite propia y carga el
catálogo agrícola al arrancar. Para crear un administrador:

```bash
docker exec -it agroasesor_hugo python manage.py createsuperuser
```

La instalación sin Docker, las variables de entorno y el detalle técnico están en el
[README de la aplicación](FASE%202/Evidencias%20Proyecto/Evidencias%20de%20sistema/Aplicaci%C3%B3n/README.md)
y en el [Manual Técnico](FASE%202/Evidencias%20Proyecto/Evidencias%20de%20documentaci%C3%B3n/Manual%20T%C3%A9cnico/Manual_Tecnico_AgroAsesor.md).

## Pruebas

```bash
python manage.py test core           # Django (desde Aplicación/)
python -m pytest -q                  # API Flask (desde Aplicación/backend_flask/)
```

GitHub Actions las ejecuta en cada cambio (`.github/workflows/pruebas.yml`).

## Seguridad

Las credenciales (Supabase, correo, Google) nunca se suben al repositorio: se configuran como variables de
entorno en Vercel. `.env.example` solo muestra los nombres de las variables.
