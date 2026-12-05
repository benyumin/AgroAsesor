# Base de datos — AgroAsesor

Evidencias de la base de datos del sistema, generadas el 4 de diciembre de 2026 a partir del código de la aplicación (carpeta `Aplicación`, migraciones `core` 0001 a 0028). El esquema documentado es el que esas migraciones crean en PostgreSQL.

| | |
|---|---|
| **Motor** | PostgreSQL en producción (Supabase, versión 17). SQLite en Docker y en local. |
| **Acceso** | ORM de Django 6 desde la aplicación web; la API Flask de consulta lee las mismas tablas. |
| **Tablas** | 30: 20 propias (`core_*`) y 10 de Django (`auth_*`, `django_*`). |
| **Detalle** | 306 columnas · 37 claves foráneas · 17 restricciones CHECK · 106 índices (incluye los de claves primarias y valores únicos). |
| **Migraciones** | 29 de la aplicación `core`, de la 0001 (28 de septiembre de 2026) a la 0028 (29 de noviembre de 2026). |

## Contenido de la carpeta

| Archivo | Qué contiene |
|---|---|
| [Modelo_Entidad_Relacion.png](Modelo_Entidad_Relacion.png) · [.svg](Modelo_Entidad_Relacion.svg) | Diagrama entidad-relación general: las 20 tablas propias y `auth_user`, con sus claves y relaciones. |
| [Modelo_Entidad_Relacion_completo.png](Modelo_Entidad_Relacion_completo.png) · [.svg](Modelo_Entidad_Relacion_completo.svg) · [.pdf](Modelo_Entidad_Relacion_completo.pdf) | El mismo diagrama con todas las columnas de cada tabla. El SVG y el PDF son vectoriales: se pueden ampliar sin perder calidad. |
| [Diccionario_de_Datos.md](Diccionario_de_Datos.md) | Las 30 tablas con sus columnas, tipos, claves, valores permitidos, restricciones, índices y relaciones. |
| [Esquema_PostgreSQL.sql](Esquema_PostgreSQL.sql) | Script SQL que crea el esquema completo en una base PostgreSQL vacía. Solo estructura, sin datos. |
| [Historial_de_Migraciones.md](Historial_de_Migraciones.md) | Las 29 migraciones de la aplicación, en orden, con su fecha y lo que cambió cada una. |
| [Herramientas/generar_evidencias_bd.py](Herramientas/generar_evidencias_bd.py) | Script que genera todos los archivos anteriores a partir de las migraciones. |

## Modelo entidad-relación

![Modelo entidad-relación de AgroAsesor](Modelo_Entidad_Relacion.png)

La versión con todas las columnas está en `Modelo_Entidad_Relacion_completo` (PNG, SVG y PDF).

## Cómo está organizada

| Dominio | Tablas | Qué guarda |
|---|---|---|
| Cuentas y acceso | `auth_user`, `core_agricultor`, `core_aceptacionpoliticas`, `core_identidadgoogle`, `core_reclamogoogleantiguo`, `core_eventovinculogoogle` | Cuentas (con correo o con Google), ficha del agricultor, aceptación de políticas y auditoría de los vínculos con Google. |
| Predios y potreros | `core_predio`, `core_potrero`, `core_prediohistorial` | Campos del agricultor con su polígono en el mapa, sus potreros y el historial de cambios. |
| Temporadas, labores y cálculos | `core_temporadacultivo`, `core_actividadagricola`, `core_calculoagricola` | Temporadas de cultivo por potrero, labores del cuaderno de campo y cálculos guardados. |
| Catálogo agrícola | `core_zona`, `core_cultivo`, `core_referenciaagronomica`, `core_tipoinsumo`, `core_insumo` | Zonas, cultivos, fichas agronómicas e insumos (semillas, fertilizantes y plaguicidas), cada uno con su fuente. |
| Registros oficiales del SAG | `core_registrolistasag`, `core_registroplaguicidasag`, `core_variedadsag` | Procedencia de los insumos y las variedades importados de los archivos del SAG. |
| Sistema | `core_cachecompartida` | Caché compartida entre las instancias del servidor. |
| Django | `auth_group`, `auth_permission`, `auth_group_permissions`, `auth_user_groups`, `auth_user_user_permissions`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session` | Permisos, sesiones, registro del administrador y control de migraciones. |

## Decisiones de diseño

- **Borrado protegido y archivado.** Un predio con potreros, o un potrero con temporadas, labores o cálculos, no se puede eliminar (`PROTECT`). Se archiva (`archivado_en`) y conserva todo su historial.
- **Historial que sobrevive.** `core_prediohistorial` y `core_eventovinculogoogle` usan `SET_NULL`: si se elimina el predio, el potrero o la cuenta, el historial queda con su resumen.
- **Catálogo con procedencia.** Los datos agronómicos llevan su fuente (`*_fuente`, `*_url`, `*_verificado`, `estado_verificacion`). Las dosis, los períodos de carencia y los rendimientos solo se completan cuando hay una fuente verificable; mientras tanto el campo queda vacío en lugar de inventar un valor.
- **Importaciones repetibles.** Las tablas del SAG guardan el archivo y la fecha de origen y tienen restricciones de unicidad (por ejemplo `numero_sag` y `variedad_sag_unica`), así que se puede importar de nuevo sin duplicar. Un producto que sale de la lista no se borra: se marca como no vigente (`en_lista_vigente`, `en_planilla_vigente`, `en_registro_vigente`).
- **Reglas dentro de la base.** Restricciones CHECK (por ejemplo, la superficie de predios y potreros debe ser mayor que cero) y valores únicos (por ejemplo, una aceptación de políticas por usuario y versión).
- **Índices para lo que más se consulta.** Además del índice de cada clave foránea, hay índices compuestos para las consultas por usuario y fecha o por potrero y fecha: `calculo_usuario_fecha`, `actividad_usuario_estado_fecha`, `temporada_potrero_fecha` y `predio_historial_fecha`.
- **Cuentas.** Las contraseñas se guardan como hash (Django), nunca en texto plano. El vínculo con Google usa el identificador permanente `sub`, y la auditoría de vínculos no guarda correos.

## Datos de referencia del catálogo

Cifras de la base de producción al 1 de diciembre de 2026. El catálogo sale de archivos oficiales del SAG. No se incluyen datos de usuarios.

| Tabla | Filas | Origen |
|---|---|---|
| `core_insumo` | 1.953 | 1.192 plaguicidas y 756 fertilizantes y similares del SAG, más 5 insumos de referencia |
| `core_registroplaguicidasag` | 1.192 | «Planilla general de plaguicidas vigentes» del SAG (26 de octubre de 2026) |
| `core_registrolistasag` | 756 | Lista de fertilizantes y bioestimulantes para agricultura orgánica del SAG (9 de noviembre de 2026) |
| `core_variedadsag` | 145 | «Registro de variedades aptas para certificación» del SAG |
| `core_cultivo` | 51 | Cultivos base de la aplicación |
| `core_tipoinsumo` | 9 | Tipos de insumo |

## Comandos de administración de la base

Están en `Aplicación/core/management/commands/` y se ejecutan con `python manage.py <comando>`.

| Comando | Qué hace |
|---|---|
| `cargar_catalogo_inicial` | Carga el catálogo inicial (`data/*.csv`) solo si la base aún no tiene cultivos. |
| `cargar_cultivos_base` | Carga los cultivos base de la zona central y la zona Melipilla (solo nombres, sin datos agronómicos). |
| `importar_catalogo` | Importa el catálogo agronómico desde JSON con validación completa (simulación por defecto). |
| `importar_lista_sag` | Importa la lista SAG de fertilizantes y bioestimulantes para agricultura orgánica (XLSX). |
| `importar_plaguicidas_sag` | Importa los insecticidas, herbicidas y fungicidas vigentes del SAG (planillas XLSX). |
| `importar_variedades_sag` | Importa las variedades del registro SAG para los cultivos de la aplicación (XLSX). |
| `estado_bd` | Muestra la ruta, el tamaño y el contenido de la base de datos en uso, y si es la oficial. |
| `respaldar_bd` | Crea un respaldo fechado de la base de datos (seguro con la aplicación encendida). |

## Cómo volver a generar estas evidencias

Hace falta PostgreSQL (con `pg_dump`), Graphviz (`dot`) y las dependencias de la aplicación.

1. Crea una base vacía y temporal, por ejemplo con `createdb agroasesor_evidencia`.
2. Desde `FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación` ejecuta:

```bash
# Linux o macOS
DATABASE_URL=postgresql://usuario:clave@localhost:5432/agroasesor_evidencia \
  python "../Base de datos/Herramientas/generar_evidencias_bd.py" --migrar --sin-ssl
```

```powershell
# PowerShell (Windows)
$env:DATABASE_URL = "postgresql://usuario:clave@localhost:5432/agroasesor_evidencia"
python "..\Base de datos\Herramientas\generar_evidencias_bd.py" --migrar --sin-ssl
```

- `--migrar` aplica las migraciones y solo funciona sobre una base vacía: si la base ya tiene tablas, el script se detiene.
- `--sin-ssl` es para un PostgreSQL local sin SSL: `settings.py` exige SSL con cualquier base PostgreSQL.
- El script solo lee la estructura. No lee datos de las tablas ni debe apuntarse a la base de producción.

Cuando cambie el esquema (nuevas migraciones) se vuelve a ejecutar y los archivos se actualizan. Las descripciones de las columnas están en el propio script (`GLOSARIO`).

## Privacidad

Estas evidencias contienen solo la estructura de la base. No incluyen datos de usuarios, credenciales, claves ni direcciones de conexión.
