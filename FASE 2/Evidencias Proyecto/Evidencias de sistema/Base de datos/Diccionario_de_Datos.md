# Diccionario de datos — AgroAsesor

Base de datos relacional de AgroAsesor (PostgreSQL en producción, accedida con el ORM de Django). Documento generado el 2026-12-04.

Se obtuvo aplicando las 29 migraciones de la aplicación (`core`, hasta la 0028) más las de Django sobre un PostgreSQL 16.15 vacío. Los **tipos, nulabilidad, claves, restricciones e índices** son los reales de PostgreSQL; las **descripciones, valores permitidos y valores por defecto** vienen de los modelos de Django (`core/models/`). No contiene datos de usuarios.

**Resumen:** 30 tablas (20 propias `core_*` y 10 de Django), 306 columnas, 37 claves foráneas.

## Cómo leer este documento

- **Tipo:** tipo de PostgreSQL (`varchar` = texto con largo máximo, `timestamptz` = fecha y hora con zona horaria, `numeric(p,s)` = decimal exacto con *p* dígitos y *s* decimales, `jsonb` = JSON).
- **Nulo:** «Sí» si la columna admite NULL.
- **Clave:** `PK` clave primaria, `FK → tabla.columna` clave foránea, `UQ` valor único.
- **Por defecto** es el valor que pone la aplicación (Django), no la base de datos: las columnas no tienen `DEFAULT` en PostgreSQL.
- **Al eliminar:** Django aplica el comportamiento de borrado en la aplicación. En la base, todas las claves foráneas son `NO ACTION` y `DEFERRABLE INITIALLY DEFERRED`. `PROTECT` impide borrar el registro referenciado, `CASCADE` borra también los dependientes y `SET_NULL` deja la columna en NULL.

## Índice de tablas

| Tabla | Dominio | Columnas | Descripción |
|---|---|---|---|
| [`auth_user`](#auth_user) | Cuentas y acceso | 11 | Cuentas de usuario del sistema (modelo `User` de Django). Los datos propios del agricultor están en `core_agricultor`. |
| [`core_agricultor`](#core_agricultor) | Cuentas y acceso | 4 | Ficha del agricultor: datos que la cuenta de Django no tiene (teléfono y comuna). El nombre y el correo viven en `auth_user`. |
| [`core_aceptacionpoliticas`](#core_aceptacionpoliticas) | Cuentas y acceso | 4 | Registro de la aceptación de las políticas de uso y privacidad de cada usuario, con la versión aceptada y la fecha. |
| [`core_identidadgoogle`](#core_identidadgoogle) | Cuentas y acceso | 7 | Vínculo permanente entre una cuenta de AgroAsesor y una cuenta de Google, por el identificador `sub` de Google. |
| [`core_reclamogoogleantiguo`](#core_reclamogoogleantiguo) | Cuentas y acceso | 6 | Lista cerrada de cuentas creadas con Google antes de guardar el `sub` (migración 0028); permite reconocerlas una sola vez. |
| [`core_eventovinculogoogle`](#core_eventovinculogoogle) | Cuentas y acceso | 7 | Auditoría de vinculaciones, reclamaciones y confirmaciones con Google. No guarda correos y sobrevive aunque se elimine la cuenta. |
| [`core_predio`](#core_predio) | Predios y potreros | 14 | Predio (campo) de un agricultor: nombre, ubicación, superficie, coordenadas y polígono dibujado en el mapa. Se archiva en lugar de borrarse. |
| [`core_potrero`](#core_potrero) | Predios y potreros | 15 | Potrero (subdivisión de un predio) con su cultivo, variedad, fechas de siembra y cosecha, superficie, perímetro y polígono. Se archiva en lugar de borrarse. |
| [`core_prediohistorial`](#core_prediohistorial) | Predios y potreros | 9 | Historial de cambios de predios y potreros (creación, edición, perímetro, superficie, cultivo asignado, archivado, restauración y eliminación). Se conserva aunque el predio o el potrero se eliminen. |
| [`core_temporadacultivo`](#core_temporadacultivo) | Temporadas, labores y cálculos | 11 | Temporada de cultivo de un potrero: cultivo, variedad, temporada agrícola, fechas de siembra y cosecha y estado. |
| [`core_actividadagricola`](#core_actividadagricola) | Temporadas, labores y cálculos | 21 | Labores agrícolas programadas y realizadas por potrero, con el registro de aplicación del cuaderno de campo (qué se aplicó, cuánto, dónde y quién). |
| [`core_calculoagricola`](#core_calculoagricola) | Temporadas, labores y cálculos | 7 | Cálculos de las calculadoras guardados por el agricultor (dosis, cobertura, población de semillas, nutrición de fertilizantes y rendimiento), con su entrada y su resultado. |
| [`core_zona`](#core_zona) | Catálogo agrícola | 4 | Zonas de referencia del catálogo, a las que se asocian predios, insumos y fichas agronómicas. |
| [`core_cultivo`](#core_cultivo) | Catálogo agrícola | 13 | Cultivos del catálogo agrícola. El rendimiento y la densidad de siembra solo se cargan cuando existe una fuente verificada. |
| [`core_referenciaagronomica`](#core_referenciaagronomica) | Catálogo agrícola | 37 | Ficha agronómica de un cultivo para una zona (y, opcionalmente, variedad y año): ventanas de siembra y cosecha, duración del ciclo, requerimientos, plagas y enfermedades, siempre con su fuente. |
| [`core_tipoinsumo`](#core_tipoinsumo) | Catálogo agrícola | 2 | Tipos de insumo del catálogo (por ejemplo semillas, fertilizantes y plaguicidas). |
| [`core_insumo`](#core_insumo) | Catálogo agrícola | 46 | Insumos agrícolas del catálogo (semillas, fertilizantes y plaguicidas), con dosis, fabricante, ingrediente activo, número SAG, carencia, reingreso y estado de verificación de la información. |
| [`core_registrolistasag`](#core_registrolistasag) | Registros oficiales del SAG | 18 | Procedencia de un insumo en la «Lista de fertilizantes y bioestimulantes autorizados para agricultura orgánica» del SAG: una fila por insumo importado, con el archivo y la fecha de la lista. |
| [`core_registroplaguicidasag`](#core_registroplaguicidasag) | Registros oficiales del SAG | 18 | Procedencia de un insumo en la «Planilla general de plaguicidas vigentes» del SAG: una fila por plaguicida importado. |
| [`core_variedadsag`](#core_variedadsag) | Registros oficiales del SAG | 13 | Variedades del «Registro de variedades aptas para certificación» del SAG, ligadas a un cultivo del catálogo. |
| [`core_cachecompartida`](#core_cachecompartida) | Sistema | 6 | Caché compartida entre las instancias del servidor (en Vercel cada instancia tiene su propia memoria): JSON firmado con vencimiento. |
| [`auth_group`](#auth_group) | Tablas internas de Django | 2 | Grupos de usuarios del sistema de permisos de Django. |
| [`auth_permission`](#auth_permission) | Tablas internas de Django | 4 | Permisos de Django (agregar, cambiar, eliminar y ver cada modelo). |
| [`auth_group_permissions`](#auth_group_permissions) | Tablas internas de Django | 3 | Permisos asignados a cada grupo (tabla intermedia). |
| [`auth_user_groups`](#auth_user_groups) | Tablas internas de Django | 3 | Grupos a los que pertenece cada usuario (tabla intermedia). |
| [`auth_user_user_permissions`](#auth_user_user_permissions) | Tablas internas de Django | 3 | Permisos asignados directamente a cada usuario (tabla intermedia). |
| [`django_admin_log`](#django_admin_log) | Tablas internas de Django | 8 | Registro de las acciones hechas en el sitio de administración de Django. |
| [`django_content_type`](#django_content_type) | Tablas internas de Django | 3 | Modelos registrados en Django; es la base del sistema de permisos. |
| [`django_migrations`](#django_migrations) | Tablas internas de Django | 4 | Control de qué migraciones se aplicaron a la base de datos. |
| [`django_session`](#django_session) | Tablas internas de Django | 3 | Sesiones de usuario. |

## 1. Cuentas y acceso

### `auth_user`

Cuentas de usuario del sistema (modelo `User` de Django). Los datos propios del agricultor están en `core_agricultor`.

Modelo Django: `auth.User` · 11 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | integer (identidad) | No | PK | Identificador interno de la cuenta. |
| `password` | varchar(128) | No | — | Contraseña guardada como hash (nunca en texto plano). |
| `last_login` | timestamptz | Sí | — | Último inicio de sesión. |
| `is_superuser` | boolean | No | — | Indica si la cuenta tiene todos los permisos. Por defecto: `False`. |
| `username` | varchar(150) | No | UQ | Nombre de usuario (único). |
| `first_name` | varchar(150) | No | — | Nombres. |
| `last_name` | varchar(150) | No | — | Apellidos. |
| `email` | varchar(254) | No | — | Correo electrónico. |
| `is_staff` | boolean | No | — | Indica si la cuenta puede entrar a las vistas de administración. Por defecto: `False`. |
| `is_active` | boolean | No | — | Indica si la cuenta está activa (las inactivas no pueden iniciar sesión). Por defecto: `True`. |
| `date_joined` | timestamptz | No | — | Fecha de registro de la cuenta. Por defecto: `now()`. |

**Referenciada desde:** `auth_user_groups.user_id`, `auth_user_user_permissions.user_id`, `core_aceptacionpoliticas.usuario_id`, `core_actividadagricola.usuario_id`, `core_agricultor.user_id`, `core_calculoagricola.usuario_id`, `core_eventovinculogoogle.usuario_id`, `core_identidadgoogle.usuario_id`, `core_predio.propietario_id`, `core_prediohistorial.usuario_id`, `core_reclamogoogleantiguo.usuario_id`, `django_admin_log.user_id`.

**Índices:**
- `auth_user_username_6821ab7c_like`: `btree (username varchar_pattern_ops)`

### `core_agricultor`

Ficha del agricultor: datos que la cuenta de Django no tiene (teléfono y comuna). El nombre y el correo viven en `auth_user`.

Modelo Django: `core.Agricultor` · 4 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `user_id` | integer | No | FK → `auth_user.id`, UQ | Cuenta de usuario a la que pertenece la ficha (una ficha por cuenta). |
| `telefono` | varchar(20) | No | — | Teléfono de contacto. |
| `comuna` | varchar(100) | No | — | Comuna del agricultor. |

**Referencia a:**
- `user_id` → `auth_user.id` (uno a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

### `core_aceptacionpoliticas`

Registro de la aceptación de las políticas de uso y privacidad de cada usuario, con la versión aceptada y la fecha.

Modelo Django: `core.AceptacionPoliticas` · 4 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | No | FK → `auth_user.id` | Usuario que aceptó las políticas. |
| `version` | varchar(20) | No | — | Versión de las políticas aceptadas. |
| `aceptada_en` | timestamptz | No | — | Fecha y hora de la aceptación. |

**Referencia a:**
- `usuario_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- UNIQUE `aceptacion_politicas_usuario_version_unica`: `UNIQUE (usuario_id, version)`

**Índices:**
- `core_aceptacionpoliticas_usuario_id_9c18793d`: `btree (usuario_id)`

### `core_identidadgoogle`

Vínculo permanente entre una cuenta de AgroAsesor y una cuenta de Google, por el identificador `sub` de Google.

Modelo Django: `core.IdentidadGoogle` · 7 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | No | FK → `auth_user.id`, UQ | Cuenta de AgroAsesor vinculada (una cuenta de Google por usuario). |
| `sub` | varchar(255) | No | UQ | Identificador permanente de la cuenta de Google (único). |
| `correo` | varchar(254) | No | — | Último correo informado por Google (solo informativo). |
| `metodo` | varchar(20) | No | — | Cómo se creó el vínculo. Valores: `registro` (Registro con Google), `legado` (Cuenta Google antigua (lista cerrada)), `clave` (Confirmada con la contraseña de la cuenta). |
| `vinculada_en` | timestamptz | No | — | Fecha y hora en que se vinculó. |
| `ultimo_acceso` | timestamptz | Sí | — | Último inicio de sesión con Google. |

**Referencia a:**
- `usuario_id` → `auth_user.id` (uno a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Índices:**
- `core_identidadgoogle_sub_c85c608c_like`: `btree (sub varchar_pattern_ops)`

### `core_reclamogoogleantiguo`

Lista cerrada de cuentas creadas con Google antes de guardar el `sub` (migración 0028); permite reconocerlas una sola vez.

Modelo Django: `core.ReclamoGoogleAntiguo` · 6 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | No | FK → `auth_user.id`, UQ | Cuenta antigua que se puede reclamar (una por usuario). |
| `correo` | varchar(254) | No | — | Correo de la cuenta cuando se creó la lista. |
| `registrado_en` | timestamptz | No | — | Fecha y hora en que se agregó a la lista. |
| `usado_en` | timestamptz | Sí | — | Fecha y hora en que se usó el reclamo; vacío mientras no se use. |
| `usado_sub` | varchar(255) | No | — | Identificador `sub` de Google con el que se reclamó. |

**Referencia a:**
- `usuario_id` → `auth_user.id` (uno a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

### `core_eventovinculogoogle`

Auditoría de vinculaciones, reclamaciones y confirmaciones con Google. No guarda correos y sobrevive aunque se elimine la cuenta.

Modelo Django: `core.EventoVinculoGoogle` · 7 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | Sí | FK → `auth_user.id` | Cuenta asociada; queda vacía si la cuenta se elimina. |
| `usuario_ref` | bigint | Sí | — | Id de la cuenta, conservado aunque ésta se elimine. |
| `tipo` | varchar(30) | No | — | Tipo de evento. Valores: `vinculada`, `confirmacion_pedida` (Confirmación pedida), `clave_rechazada` (Contraseña rechazada al vincular), `desvinculada` (Desvinculada (administración)). |
| `detalle` | varchar(40) | No | — | Detalle breve del evento. |
| `sub` | varchar(255) | No | — | Identificador de Google involucrado. |
| `creado` | timestamptz | No | — | Fecha y hora del evento. |

**Referencia a:**
- `usuario_id` → `auth_user.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).

**Restricciones:**
- CHECK `core_eventovinculogoogle_usuario_ref_check`: `CHECK ((usuario_ref >= 0))`

**Índices:**
- `core_eventovinculogoogle_usuario_id_1414cf26`: `btree (usuario_id)`

## 2. Predios y potreros

### `core_predio`

Predio (campo) de un agricultor: nombre, ubicación, superficie, coordenadas y polígono dibujado en el mapa. Se archiva en lugar de borrarse.

Modelo Django: `core.Predio` · 14 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `propietario_id` | integer | No | FK → `auth_user.id` | Usuario dueño del predio. |
| `nombre` | varchar(150) | No | — | Nombre del predio. |
| `ubicacion` | varchar(255) | No | — | Ubicación o referencia del predio. |
| `descripcion` | text | No | — | Descripción del predio. |
| `observaciones` | text | No | — | Observaciones del predio. |
| `superficie_ha` | numeric(12,4) | No | — | Superficie, en hectáreas (mayor que cero). |
| `latitud` | double precision | Sí | — | Latitud del centro del predio. |
| `longitud` | double precision | Sí | — | Longitud del centro del predio. |
| `geojson` | jsonb | Sí | — | Polígono del predio dibujado en el mapa (GeoJSON). |
| `zona_id` | bigint | Sí | FK → `core_zona.id` | Zona del catálogo a la que pertenece el predio (opcional). |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última modificación. |
| `archivado_en` | timestamptz | Sí | — | Fecha y hora en que se archivó; vacío si está en uso. |

**Referencia a:**
- `propietario_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `zona_id` → `core_zona.id` (muchos a uno, opcional). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Referenciada desde:** `core_potrero.predio_id`, `core_prediohistorial.predio_id`.

**Restricciones:**
- CHECK `predio_superficie_positiva`: `CHECK ((superficie_ha > (0)::numeric))`

**Índices:**
- `core_predio_propietario_id_8f611072`: `btree (propietario_id)`
- `core_predio_zona_id_1e662f03`: `btree (zona_id)`

### `core_potrero`

Potrero (subdivisión de un predio) con su cultivo, variedad, fechas de siembra y cosecha, superficie, perímetro y polígono. Se archiva en lugar de borrarse.

Modelo Django: `core.Potrero` · 15 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `predio_id` | bigint | No | FK → `core_predio.id` | Predio al que pertenece el potrero. |
| `nombre` | varchar(150) | No | — | Nombre del potrero. |
| `cultivo_id` | bigint | Sí | FK → `core_cultivo.id` | Cultivo del potrero (opcional). |
| `variedad` | varchar(150) | No | — | Variedad sembrada. |
| `fecha_siembra` | date | Sí | — | Fecha de siembra. |
| `fecha_cosecha` | date | Sí | — | Fecha de cosecha. |
| `superficie_ha` | numeric(12,4) | No | — | Superficie, en hectáreas (mayor que cero). |
| `perimetro` | jsonb | No | — | Puntos del perímetro del potrero (lista JSON). Por defecto: `[]`. |
| `geojson` | jsonb | Sí | — | Polígono del potrero dibujado en el mapa (GeoJSON). |
| `latitud` | double precision | Sí | — | Latitud del centro del potrero. |
| `longitud` | double precision | Sí | — | Longitud del centro del potrero. |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última modificación. |
| `archivado_en` | timestamptz | Sí | — | Fecha y hora en que se archivó; vacío si está en uso. |

**Referencia a:**
- `cultivo_id` → `core_cultivo.id` (muchos a uno, opcional). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `predio_id` → `core_predio.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Referenciada desde:** `core_actividadagricola.potrero_id`, `core_calculoagricola.potrero_id`, `core_prediohistorial.potrero_id`, `core_temporadacultivo.potrero_id`.

**Restricciones:**
- CHECK `potrero_superficie_positiva`: `CHECK ((superficie_ha > (0)::numeric))`

**Índices:**
- `core_potrero_cultivo_id_e6b9b07b`: `btree (cultivo_id)`
- `core_potrero_predio_id_1faafb13`: `btree (predio_id)`

### `core_prediohistorial`

Historial de cambios de predios y potreros (creación, edición, perímetro, superficie, cultivo asignado, archivado, restauración y eliminación). Se conserva aunque el predio o el potrero se eliminen.

Modelo Django: `core.PredioHistorial` · 9 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `predio_id` | bigint | Sí | FK → `core_predio.id` | Predio afectado; queda vacío si el predio se elimina. |
| `potrero_id` | bigint | Sí | FK → `core_potrero.id` | Potrero afectado, si corresponde; queda vacío si el potrero se elimina. |
| `usuario_id` | integer | Sí | FK → `auth_user.id` | Usuario que hizo el cambio; queda vacío si la cuenta se elimina. |
| `accion` | varchar(32) | No | — | Acción registrada. Valores: `created` (Predio creado), `updated` (Datos del predio modificados), `perimeter_updated` (Perímetro modificado), `area_updated` (Superficie modificada), `plot_created` (Potrero creado), `plot_updated` (Potrero modificado), `crop_assigned` (Cultivo asignado por temporada), `archived` (Predio archivado), `restored` (Predio restaurado), `deleted` (Predio eliminado), `plot_archived` (Potrero archivado), `plot_restored` (Potrero restaurado), `plot_deleted` (Potrero eliminado). |
| `resumen` | text | No | — | Resumen legible del cambio. |
| `creado` | timestamptz | No | — | Fecha y hora del cambio. |
| `superficie_anterior_ha` | numeric(12,4) | Sí | — | Superficie antes del cambio, en hectáreas. |
| `superficie_nueva_ha` | numeric(12,4) | Sí | — | Superficie después del cambio, en hectáreas. |

**Referencia a:**
- `potrero_id` → `core_potrero.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `predio_id` → `core_predio.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `usuario_id` → `auth_user.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).

**Índices:**
- `core_prediohistorial_potrero_id_25502593`: `btree (potrero_id)`
- `core_prediohistorial_predio_id_17917293`: `btree (predio_id)`
- `core_prediohistorial_usuario_id_206ce725`: `btree (usuario_id)`
- `predio_historial_fecha`: `btree (predio_id, creado DESC)`

## 3. Temporadas, labores y cálculos

### `core_temporadacultivo`

Temporada de cultivo de un potrero: cultivo, variedad, temporada agrícola, fechas de siembra y cosecha y estado.

Modelo Django: `core.TemporadaCultivo` · 11 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `potrero_id` | bigint | No | FK → `core_potrero.id` | Potrero de la temporada. |
| `cultivo_id` | bigint | No | FK → `core_cultivo.id` | Cultivo de la temporada. |
| `variedad` | varchar(150) | No | — | Variedad. |
| `temporada_agricola` | varchar(9) | No | — | Temporada agrícola, en formato AAAA-AAAA (por ejemplo 2026-2027). |
| `fecha_siembra` | date | Sí | — | Fecha de siembra. |
| `fecha_cosecha` | date | Sí | — | Fecha de cosecha. |
| `estado` | varchar(12) | No | — | Estado de la temporada. Valores: `planned` (Planificada), `sown` (Sembrada), `harvested` (Cosechada), `closed` (Cerrada). Por defecto: `'planned'`. |
| `observaciones` | text | No | — | Observaciones de la temporada. |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última modificación. |

**Referencia a:**
- `cultivo_id` → `core_cultivo.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `potrero_id` → `core_potrero.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Referenciada desde:** `core_actividadagricola.temporada_id`.

**Índices:**
- `core_temporadacultivo_cultivo_id_d4c14c9e`: `btree (cultivo_id)`
- `core_temporadacultivo_potrero_id_928ab526`: `btree (potrero_id)`
- `temporada_potrero_fecha`: `btree (potrero_id, fecha_siembra DESC)`

### `core_actividadagricola`

Labores agrícolas programadas y realizadas por potrero, con el registro de aplicación del cuaderno de campo (qué se aplicó, cuánto, dónde y quién).

Modelo Django: `core.ActividadAgricola` · 21 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | No | FK → `auth_user.id` | Usuario dueño de la labor. |
| `potrero_id` | bigint | No | FK → `core_potrero.id` | Potrero donde se realiza la labor. |
| `nombre` | varchar(180) | No | — | Nombre de la labor. |
| `tipo` | varchar(32) | No | — | Tipo de labor. Valores: `preparacion` (Preparación), `siembra`, `fertilizacion` (Fertilización), `riego`, `monitoreo`, `control_fitosanitario` (Control fitosanitario), `cosecha`, `otra`. |
| `fecha_programada` | date | No | — | Fecha programada. |
| `estado` | varchar(12) | No | — | Estado de la labor. Valores: `pendiente`, `completada`, `cancelada`. Por defecto: `'pendiente'`. |
| `prioridad` | varchar(8) | No | — | Prioridad de la labor. Valores: `alta`, `media`, `baja`. Por defecto: `'media'`. |
| `temporada_id` | bigint | Sí | FK → `core_temporadacultivo.id` | Temporada de cultivo asociada (opcional). |
| `insumo_id` | bigint | Sí | FK → `core_insumo.id` | Insumo del catálogo aplicado (opcional). |
| `insumo_otro` | varchar(150) | No | — | Insumo aplicado que no está en el catálogo (texto libre). |
| `dosis` | numeric(12,3) | Sí | — | Dosis aplicada. |
| `unidad_dosis` | varchar(20) | No | — | Unidad de la dosis aplicada. |
| `superficie_ha` | numeric(12,4) | Sí | — | Superficie tratada, en hectáreas. |
| `objetivo` | varchar(150) | No | — | Objetivo de la labor. |
| `responsable` | varchar(150) | No | — | Persona responsable. |
| `fecha_realizada` | date | Sí | — | Fecha en que se realizó. |
| `condiciones_clima` | varchar(255) | No | — | Condiciones del clima al aplicar. |
| `observaciones` | text | No | — | Observaciones de la labor. |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última modificación. |

**Referencia a:**
- `insumo_id` → `core_insumo.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `potrero_id` → `core_potrero.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `temporada_id` → `core_temporadacultivo.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `usuario_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Índices:**
- `actividad_usuario_estado_fecha`: `btree (usuario_id, estado, fecha_programada)`
- `core_actividadagricola_insumo_id_a3653a6a`: `btree (insumo_id)`
- `core_actividadagricola_potrero_id_dd4e13f8`: `btree (potrero_id)`
- `core_actividadagricola_temporada_id_cecbcfa8`: `btree (temporada_id)`
- `core_actividadagricola_usuario_id_2e1ac1af`: `btree (usuario_id)`

### `core_calculoagricola`

Cálculos de las calculadoras guardados por el agricultor (dosis, cobertura, población de semillas, nutrición de fertilizantes y rendimiento), con su entrada y su resultado.

Modelo Django: `core.CalculoAgricola` · 7 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `usuario_id` | integer | No | FK → `auth_user.id` | Usuario que guardó el cálculo. |
| `potrero_id` | bigint | No | FK → `core_potrero.id` | Potrero para el que se hizo el cálculo. |
| `operacion` | varchar(24) | No | — | Tipo de cálculo realizado. Valores: `dose` (Dosis), `coverage` (Cobertura), `seed_population` (Población de semillas), `fertilizer_nutrition` (Nutrición), `yield` (Rendimiento). |
| `entrada` | jsonb | No | — | Datos de entrada del cálculo (JSON). Por defecto: `{}`. |
| `resultado` | jsonb | No | — | Resultado del cálculo (JSON). Por defecto: `{}`. |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |

**Referencia a:**
- `potrero_id` → `core_potrero.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `usuario_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Índices:**
- `calculo_usuario_fecha`: `btree (usuario_id, creado DESC)`
- `core_calculoagricola_potrero_id_eae753cd`: `btree (potrero_id)`
- `core_calculoagricola_usuario_id_4bf11325`: `btree (usuario_id)`

## 4. Catálogo agrícola

### `core_zona`

Zonas de referencia del catálogo, a las que se asocian predios, insumos y fichas agronómicas.

Modelo Django: `core.Zona` · 4 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `nombre` | varchar(100) | No | UQ | Nombre de la zona (único). |
| `descripcion` | text | No | — | Descripción de la zona. |
| `activo` | boolean | No | — | Indica si la zona está disponible. Por defecto: `True`. |

**Referenciada desde:** `core_insumo.zona_id`, `core_predio.zona_id`, `core_referenciaagronomica.zona_id`.

**Índices:**
- `core_zona_nombre_b088f120_like`: `btree (nombre varchar_pattern_ops)`

### `core_cultivo`

Cultivos del catálogo agrícola. El rendimiento y la densidad de siembra solo se cargan cuando existe una fuente verificada.

Modelo Django: `core.Cultivo` · 13 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `nombre` | varchar(150) | No | UQ | Nombre del cultivo (único). |
| `descripcion` | text | No | — | Descripción del cultivo. |
| `rendimiento_ton_ha` | numeric(8,2) | Sí | — | Rendimiento de referencia, en toneladas por hectárea. |
| `densidad_siembra` | numeric(10,3) | Sí | — | Densidad de siembra de referencia. |
| `unidad_siembra` | varchar(20) | No | — | Unidad de la densidad de siembra. Por defecto: `'kg'`. |
| `rendimiento_fuente` | varchar(255) | No | — | Fuente del rendimiento. |
| `rendimiento_url` | varchar(200) | No | — | Enlace a la fuente del rendimiento. |
| `rendimiento_verificado` | date | Sí | — | Fecha en que se verificó el rendimiento. |
| `densidad_fuente` | varchar(255) | No | — | Fuente de la densidad de siembra. |
| `densidad_url` | varchar(200) | No | — | Enlace a la fuente de la densidad de siembra. |
| `densidad_verificada` | date | Sí | — | Fecha en que se verificó la densidad de siembra. |
| `activo` | boolean | No | — | Indica si el cultivo se ofrece en el catálogo. Por defecto: `True`. |

**Referenciada desde:** `core_insumo.cultivo_id`, `core_potrero.cultivo_id`, `core_referenciaagronomica.cultivo_id`, `core_temporadacultivo.cultivo_id`, `core_variedadsag.cultivo_id`.

**Índices:**
- `core_cultivo_nombre_c74c516b_like`: `btree (nombre varchar_pattern_ops)`

### `core_referenciaagronomica`

Ficha agronómica de un cultivo para una zona (y, opcionalmente, variedad y año): ventanas de siembra y cosecha, duración del ciclo, requerimientos, plagas y enfermedades, siempre con su fuente.

Modelo Django: `core.ReferenciaAgronomica` · 37 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `cultivo_id` | bigint | No | FK → `core_cultivo.id` | Cultivo al que corresponde la ficha. |
| `zona_id` | bigint | No | FK → `core_zona.id` | Zona a la que aplica la ficha. |
| `anio_referencia` | smallint | Sí | — | Año de la referencia; vacío para una ventana recurrente anual. |
| `variedad` | varchar(150) | No | — | Variedad a la que aplica. |
| `nombre_cientifico` | varchar(180) | No | — | Nombre científico. |
| `familia_botanica` | varchar(150) | No | — | Familia botánica. |
| `tipo_cultivo` | varchar(100) | No | — | Tipo de cultivo. |
| `condicion_siembra` | text | No | — | Condiciones de siembra. |
| `requerimientos` | text | No | — | Requerimientos del cultivo. |
| `profundidad_siembra` | varchar(100) | No | — | Profundidad de siembra. |
| `etapas_fenologicas` | text | No | — | Etapas fenológicas. |
| `condiciones_crecimiento` | text | No | — | Condiciones de crecimiento. |
| `manejo_general` | text | No | — | Manejo general del cultivo. |
| `indicadores_madurez` | text | No | — | Indicadores de madurez. |
| `consideraciones_cosecha` | text | No | — | Consideraciones para la cosecha. |
| `plagas` | text | No | — | Plagas asociadas al cultivo. |
| `enfermedades` | text | No | — | Enfermedades asociadas al cultivo. |
| `malezas` | text | No | — | Malezas asociadas al cultivo. |
| `manejo_integrado` | text | No | — | Manejo integrado de plagas, enfermedades y malezas. |
| `siembra_inicio_mes` | smallint | Sí | — | Mes de inicio de la ventana de siembra. |
| `siembra_inicio_dia` | smallint | Sí | — | Día de inicio de la ventana de siembra. |
| `siembra_fin_mes` | smallint | Sí | — | Mes de término de la ventana de siembra. |
| `siembra_fin_dia` | smallint | Sí | — | Día de término de la ventana de siembra. |
| `cosecha_inicio_mes` | smallint | Sí | — | Mes de inicio de la ventana de cosecha. |
| `cosecha_inicio_dia` | smallint | Sí | — | Día de inicio de la ventana de cosecha. |
| `cosecha_fin_mes` | smallint | Sí | — | Mes de término de la ventana de cosecha. |
| `cosecha_fin_dia` | smallint | Sí | — | Día de término de la ventana de cosecha. |
| `duracion_ciclo_dias` | smallint | Sí | — | Duración del ciclo del cultivo, en días. |
| `rendimiento_ton_ha` | numeric(10,2) | Sí | — | Rendimiento de referencia, en toneladas por hectárea. |
| `institucion_fuente` | varchar(255) | No | — | Institución que publica la fuente. |
| `documento_fuente` | varchar(255) | No | — | Documento de donde sale el dato. |
| `url_fuente` | varchar(200) | No | — | Enlace a la fuente. |
| `fecha_consulta_fuente` | date | Sí | — | Fecha en que se consultó la fuente. |
| `estado` | varchar(12) | No | — | Estado de la ficha en el proceso de revisión. Valores: `draft` (Borrador), `verified` (Verificada con fuente), `retired` (Retirada). Por defecto: `'draft'`. |
| `creado` | timestamptz | No | — | Fecha y hora de creación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última modificación. |

**Referencia a:**
- `cultivo_id` → `core_cultivo.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `zona_id` → `core_zona.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Restricciones:**
- CHECK `core_referenciaagronomica_anio_referencia_check`: `CHECK ((anio_referencia >= 0))`
- CHECK `core_referenciaagronomica_cosecha_fin_dia_check`: `CHECK ((cosecha_fin_dia >= 0))`
- CHECK `core_referenciaagronomica_cosecha_fin_mes_check`: `CHECK ((cosecha_fin_mes >= 0))`
- CHECK `core_referenciaagronomica_cosecha_inicio_dia_check`: `CHECK ((cosecha_inicio_dia >= 0))`
- CHECK `core_referenciaagronomica_cosecha_inicio_mes_check`: `CHECK ((cosecha_inicio_mes >= 0))`
- CHECK `core_referenciaagronomica_duracion_ciclo_dias_check`: `CHECK ((duracion_ciclo_dias >= 0))`
- CHECK `core_referenciaagronomica_siembra_fin_dia_check`: `CHECK ((siembra_fin_dia >= 0))`
- CHECK `core_referenciaagronomica_siembra_fin_mes_check`: `CHECK ((siembra_fin_mes >= 0))`
- CHECK `core_referenciaagronomica_siembra_inicio_dia_check`: `CHECK ((siembra_inicio_dia >= 0))`
- CHECK `core_referenciaagronomica_siembra_inicio_mes_check`: `CHECK ((siembra_inicio_mes >= 0))`

**Índices:**
- `core_referenciaagronomica_cultivo_id_bda102a9`: `btree (cultivo_id)`
- `core_referenciaagronomica_zona_id_371ae1e2`: `btree (zona_id)`
- `uniq_agro_ref_crop_zone_variety`: `UNIQUE btree (cultivo_id, zona_id, anio_referencia, lower((variedad)::text))`

### `core_tipoinsumo`

Tipos de insumo del catálogo (por ejemplo semillas, fertilizantes y plaguicidas).

Modelo Django: `core.TipoInsumo` · 2 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `nombre` | varchar(100) | No | UQ | Nombre del tipo de insumo (único). |

**Referenciada desde:** `core_insumo.tipo_id`.

**Índices:**
- `core_tipoinsumo_nombre_b6955ef6_like`: `btree (nombre varchar_pattern_ops)`

### `core_insumo`

Insumos agrícolas del catálogo (semillas, fertilizantes y plaguicidas), con dosis, fabricante, ingrediente activo, número SAG, carencia, reingreso y estado de verificación de la información.

Modelo Django: `core.Insumo` · 46 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `tipo_id` | bigint | No | FK → `core_tipoinsumo.id` | Tipo de insumo. |
| `cultivo_id` | bigint | Sí | FK → `core_cultivo.id` | Cultivo específico del insumo (opcional). |
| `zona_id` | bigint | Sí | FK → `core_zona.id` | Zona a la que aplica el insumo (opcional). |
| `nombre` | varchar(150) | No | — | Nombre comercial del insumo. |
| `descripcion` | text | No | — | Descripción del insumo. |
| `dosis_hectarea` | numeric(10,3) | Sí | — | Dosis por hectárea; solo se carga cuando hay fuente verificada. |
| `unidad_dosis` | varchar(50) | No | — | Unidad de la dosis por hectárea. |
| `dosis_maxima_hectarea` | numeric(10,3) | Sí | — | Dosis máxima por hectárea. |
| `unidad_dosis_maxima` | varchar(50) | No | — | Unidad de la dosis máxima. |
| `vigente` | boolean | No | — | Indica si el insumo sigue vigente en el catálogo. Por defecto: `True`. |
| `vigencia_desde` | date | Sí | — | Fecha desde la que el producto está vigente (vacía si no se informa). |
| `vigencia_hasta` | date | Sí | — | Fecha hasta la que el producto está vigente (vacía si no vence). |
| `fabricante` | varchar(150) | No | — | Fabricante o titular del producto. |
| `estado_verificacion` | varchar(12) | No | — | Estado de verificación de la información del insumo. Valores: `unverified` (Información no verificada), `verified` (Verificado con fuente), `restricted` (Restringido), `cancelled` (Registro cancelado). Por defecto: `'unverified'`. |
| `fuente_nombre` | varchar(255) | No | — | Nombre de la fuente de los datos. |
| `fuente_url` | varchar(200) | No | — | Enlace a la fuente de los datos. |
| `fecha_verificacion` | date | Sí | — | Fecha de la última verificación. |
| `dosis_verificada` | boolean | No | — | Indica si la dosis fue verificada con la etiqueta o una fuente oficial. Por defecto: `False`. |
| `dosis_fuente` | varchar(255) | No | — | Fuente de la dosis. |
| `etiqueta_url` | varchar(200) | No | — | Enlace a la etiqueta del producto. |
| `hoja_seguridad_url` | varchar(200) | No | — | Enlace a la hoja de seguridad. |
| `ingrediente_activo` | varchar(255) | No | — | Ingrediente(s) activo(s). |
| `concentracion` | varchar(100) | No | — | Concentración del ingrediente activo. |
| `formulacion` | varchar(100) | No | — | Formulación del producto. |
| `numero_autorizacion_sag` | varchar(100) | No | — | Número de registro o autorización del SAG. |
| `cultivos_autorizados` | jsonb | No | — | Cultivos autorizados en la etiqueta (lista JSON). Por defecto: `[]`. |
| `objetivos_control` | jsonb | No | — | Plagas o malezas objetivo del producto (lista JSON). Por defecto: `[]`. |
| `restricciones` | text | No | — | Restricciones de uso. |
| `modo_aplicacion` | text | No | — | Modo de aplicación. |
| `periodo_carencia` | varchar(100) | No | — | Período de carencia indicado en la etiqueta. |
| `tiempo_reingreso` | varchar(100) | No | — | Tiempo de reingreso al cultivo tras aplicar. |
| `precauciones_ambientales` | text | No | — | Precauciones ambientales. |
| `advertencia_polinizadores` | text | No | — | Advertencia para polinizadores. |
| `presentacion_cantidad` | numeric(12,3) | Sí | — | Cantidad por envase. |
| `presentacion_unidad` | varchar(50) | No | — | Unidad de la presentación. |
| `composicion_nutricional` | varchar(255) | No | — | Composición nutricional declarada. |
| `nitrogeno_pct` | numeric(6,3) | Sí | — | Nitrógeno (N), en porcentaje. |
| `fosforo_p2o5_pct` | numeric(6,3) | Sí | — | Fósforo (P₂O₅), en porcentaje. |
| `potasio_k2o_pct` | numeric(6,3) | Sí | — | Potasio (K₂O), en porcentaje. |
| `variedad_semilla` | varchar(150) | No | — | Variedad de la semilla. |
| `tipo_semilla` | varchar(100) | No | — | Tipo de semilla. |
| `plantas_objetivo_m2` | numeric(12,3) | Sí | — | Plantas objetivo por metro cuadrado. |
| `peso_mil_semillas_g` | numeric(10,3) | Sí | — | Peso de mil semillas, en gramos. |
| `germinacion_pct` | numeric(5,2) | Sí | — | Germinación, en porcentaje. |
| `pureza_pct` | numeric(5,2) | Sí | — | Pureza, en porcentaje. |

**Referencia a:**
- `cultivo_id` → `core_cultivo.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `tipo_id` → `core_tipoinsumo.id` (muchos a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).
- `zona_id` → `core_zona.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).

**Referenciada desde:** `core_actividadagricola.insumo_id`, `core_registrolistasag.insumo_id`, `core_registroplaguicidasag.insumo_id`.

**Índices:**
- `core_insumo_cultivo_id_14918a05`: `btree (cultivo_id)`
- `core_insumo_tipo_id_7e046211`: `btree (tipo_id)`
- `core_insumo_zona_id_1e0b3323`: `btree (zona_id)`

## 5. Registros oficiales del SAG

### `core_registrolistasag`

Procedencia de un insumo en la «Lista de fertilizantes y bioestimulantes autorizados para agricultura orgánica» del SAG: una fila por insumo importado, con el archivo y la fecha de la lista.

Modelo Django: `core.RegistroListaSAG` · 18 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `insumo_id` | bigint | No | FK → `core_insumo.id`, UQ | Insumo al que corresponde el registro (uno a uno). |
| `clave` | varchar(64) | No | UQ | Huella del nombre, fabricante y sustancia normalizados; identifica el registro entre versiones de la lista (único). |
| `numero_lista` | integer | Sí | — | Número («N°») del producto en el archivo; es solo la posición y cambia entre versiones. |
| `nombre_comercial` | varchar(255) | No | — | Nombre comercial del producto. |
| `sustancia_activa` | text | No | — | Sustancia activa o composición declarada. |
| `fabricante` | varchar(255) | No | — | Fabricante. |
| `funcion` | varchar(255) | No | — | Función declarada del producto. |
| `clasificacion` | varchar(32) | No | — | Clasificación del producto. Valores: `fertilizante`, `bioestimulante`, `fertilizante_bioestimulante` (Fertilizante y bioestimulante), `biofertilizante` (Biofertilizante o inoculante), `enmienda` (Enmienda o acondicionador de suelo), `otro` (Otro uso declarado). |
| `fecha_autorizacion` | date | Sí | — | Fecha de autorización. |
| `observaciones` | text | No | — | Observaciones del archivo. |
| `fecha_lista` | date | No | — | Fecha de actualización de la lista. |
| `archivo_fuente` | varchar(255) | No | — | Nombre del archivo importado. |
| `url_fuente` | varchar(200) | No | — | Enlace al archivo del SAG. |
| `en_lista_vigente` | boolean | No | — | Falso si el producto ya no aparece en la última lista importada (el registro no se borra). Por defecto: `True`. |
| `insumo_creado_por_importacion` | boolean | No | — | Falso cuando el registro se vinculó a un insumo que el administrador ya tenía en el catálogo. Por defecto: `True`. |
| `importado` | timestamptz | No | — | Fecha y hora de la primera importación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última actualización. |

**Referencia a:**
- `insumo_id` → `core_insumo.id` (uno a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Restricciones:**
- CHECK `core_registrolistasag_numero_lista_check`: `CHECK ((numero_lista >= 0))`

**Índices:**
- `core_registrolistasag_clasificacion_955e9d31`: `btree (clasificacion)`
- `core_registrolistasag_clasificacion_955e9d31_like`: `btree (clasificacion varchar_pattern_ops)`
- `core_registrolistasag_clave_1191e65a_like`: `btree (clave varchar_pattern_ops)`
- `core_registrolistasag_en_lista_vigente_478ad68f`: `btree (en_lista_vigente)`
- `core_registrolistasag_insumo_creado_por_importacion_374d8659`: `btree (insumo_creado_por_importacion)`

### `core_registroplaguicidasag`

Procedencia de un insumo en la «Planilla general de plaguicidas vigentes» del SAG: una fila por plaguicida importado.

Modelo Django: `core.RegistroPlaguicidaSAG` · 18 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `insumo_id` | bigint | No | FK → `core_insumo.id`, UQ | Insumo al que corresponde el registro (uno a uno). |
| `numero_sag` | varchar(20) | No | UQ | Número de registro SAG (único). |
| `nombre_comercial` | varchar(255) | No | — | Nombre comercial del producto. |
| `titular` | varchar(255) | No | — | Titular del registro. |
| `sustancias_activas` | text | No | — | Sustancias activas. |
| `concentracion` | varchar(255) | No | — | Concentración. |
| `aptitud` | varchar(255) | No | — | Aptitud (uso declarado) del producto en la planilla. |
| `formulacion` | varchar(255) | No | — | Formulación. |
| `anio_primera_autorizacion` | smallint | Sí | — | Año de la primera autorización. |
| `anio_vencimiento` | smallint | Sí | — | Año de vencimiento de la autorización. |
| `fecha_planilla` | date | No | — | Fecha de la planilla de vigentes del SAG. |
| `archivo_fuente` | varchar(255) | No | — | Nombre del archivo importado. |
| `url_fuente` | varchar(200) | No | — | Enlace al archivo del SAG. |
| `en_planilla_vigente` | boolean | No | — | Falso si el producto ya no aparece en la última planilla importada (el registro no se borra). Por defecto: `True`. |
| `insumo_creado_por_importacion` | boolean | No | — | Falso cuando el registro se vinculó a un insumo que el administrador ya tenía (mismo número SAG). Por defecto: `True`. |
| `importado` | timestamptz | No | — | Fecha y hora de la primera importación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última actualización. |

**Referencia a:**
- `insumo_id` → `core_insumo.id` (uno a uno, obligatoria). Al eliminar: PROTECT (impide eliminar el registro referenciado).

**Restricciones:**
- CHECK `core_registroplaguicidasag_anio_primera_autorizacion_check`: `CHECK ((anio_primera_autorizacion >= 0))`
- CHECK `core_registroplaguicidasag_anio_vencimiento_check`: `CHECK ((anio_vencimiento >= 0))`

**Índices:**
- `core_registroplaguicidasag_en_planilla_vigente_3c81d44d`: `btree (en_planilla_vigente)`
- `core_registroplaguicidasag_insumo_creado_por_importac_a5b88b4b`: `btree (insumo_creado_por_importacion)`
- `core_registroplaguicidasag_numero_sag_1c094178_like`: `btree (numero_sag varchar_pattern_ops)`

### `core_variedadsag`

Variedades del «Registro de variedades aptas para certificación» del SAG, ligadas a un cultivo del catálogo.

Modelo Django: `core.VariedadSAG` · 13 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `cultivo_id` | bigint | No | FK → `core_cultivo.id` | Cultivo del catálogo al que pertenece la variedad. |
| `especie` | varchar(150) | No | — | Especie según el registro. |
| `nombre_cientifico` | varchar(150) | No | — | Nombre científico. |
| `variedad` | varchar(150) | No | — | Nombre de la variedad. |
| `mantenedor` | varchar(255) | No | — | Mantenedor (titular) de la variedad. |
| `registro` | varchar(12) | No | — | Tipo de registro de la variedad. Valores: `comercial` (Variedades comerciales), `local` (Variedades locales). |
| `actualizacion` | varchar(40) | No | — | Actualización declarada en la hoja del archivo (por ejemplo «ABRIL 2026»). |
| `archivo_fuente` | varchar(255) | No | — | Nombre del archivo importado. |
| `url_fuente` | varchar(200) | No | — | Enlace al archivo del SAG. |
| `en_registro_vigente` | boolean | No | — | Falso si la variedad ya no aparece en el último registro importado. Por defecto: `True`. |
| `importado` | timestamptz | No | — | Fecha y hora de la primera importación. |
| `actualizado` | timestamptz | No | — | Fecha y hora de la última actualización. |

**Referencia a:**
- `cultivo_id` → `core_cultivo.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- UNIQUE `variedad_sag_unica`: `UNIQUE (especie, variedad)`

**Índices:**
- `core_variedadsag_cultivo_id_da0929a9`: `btree (cultivo_id)`
- `core_variedadsag_en_registro_vigente_79277138`: `btree (en_registro_vigente)`

## 6. Sistema

### `core_cachecompartida`

Caché compartida entre las instancias del servidor (en Vercel cada instancia tiene su propia memoria): JSON firmado con vencimiento.

Modelo Django: `core.CacheCompartida` · 6 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `clave` | varchar(80) | No | UQ | Clave de la entrada (única). |
| `carga` | text | No | — | Contenido guardado (JSON en texto). |
| `firma` | varchar(64) | No | — | Firma HMAC-SHA256 de la entrada; una fila con firma inválida se ignora. |
| `obtenido_en` | timestamptz | No | — | Fecha y hora en que se obtuvo el dato. |
| `vence_en` | timestamptz | No | — | Fecha y hora de vencimiento de la entrada. |

**Índices:**
- `core_cachecompartida_clave_79f1d04e_like`: `btree (clave varchar_pattern_ops)`

## 7. Tablas internas de Django

### `auth_group`

Grupos de usuarios del sistema de permisos de Django.

Modelo Django: `auth.Group` · 2 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | integer (identidad) | No | PK | Identificador interno (clave primaria). |
| `name` | varchar(150) | No | UQ | Nombre del grupo (único). |

**Referenciada desde:** `auth_group_permissions.group_id`, `auth_user_groups.group_id`.

**Índices:**
- `auth_group_name_a6ea08ec_like`: `btree (name varchar_pattern_ops)`

### `auth_permission`

Permisos de Django (agregar, cambiar, eliminar y ver cada modelo).

Modelo Django: `auth.Permission` · 4 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | integer (identidad) | No | PK | Identificador interno (clave primaria). |
| `name` | varchar(255) | No | — | Nombre legible del permiso. |
| `content_type_id` | integer | No | FK → `django_content_type.id` | Modelo al que aplica el permiso. |
| `codename` | varchar(100) | No | — | Código del permiso. |

**Referencia a:**
- `content_type_id` → `django_content_type.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Referenciada desde:** `auth_group_permissions.permission_id`, `auth_user_user_permissions.permission_id`.

**Restricciones:**
- UNIQUE `auth_permission_content_type_id_codename_01ab375a_uniq`: `UNIQUE (content_type_id, codename)`

**Índices:**
- `auth_permission_content_type_id_2f476e4b`: `btree (content_type_id)`

### `auth_group_permissions`

Permisos asignados a cada grupo (tabla intermedia).

Modelo Django: `auth.Group_permissions` · 3 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `group_id` | integer | No | FK → `auth_group.id` | Grupo. |
| `permission_id` | integer | No | FK → `auth_permission.id` | Permiso asignado al grupo. |

**Referencia a:**
- `group_id` → `auth_group.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).
- `permission_id` → `auth_permission.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- UNIQUE `auth_group_permissions_group_id_permission_id_0cd325b0_uniq`: `UNIQUE (group_id, permission_id)`

**Índices:**
- `auth_group_permissions_group_id_b120cbf9`: `btree (group_id)`
- `auth_group_permissions_permission_id_84c5c92e`: `btree (permission_id)`

### `auth_user_groups`

Grupos a los que pertenece cada usuario (tabla intermedia).

Modelo Django: `auth.User_groups` · 3 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `user_id` | integer | No | FK → `auth_user.id` | Usuario. |
| `group_id` | integer | No | FK → `auth_group.id` | Grupo al que pertenece. |

**Referencia a:**
- `group_id` → `auth_group.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).
- `user_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- UNIQUE `auth_user_groups_user_id_group_id_94350c0c_uniq`: `UNIQUE (user_id, group_id)`

**Índices:**
- `auth_user_groups_group_id_97559544`: `btree (group_id)`
- `auth_user_groups_user_id_6a12ed8b`: `btree (user_id)`

### `auth_user_user_permissions`

Permisos asignados directamente a cada usuario (tabla intermedia).

Modelo Django: `auth.User_user_permissions` · 3 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `user_id` | integer | No | FK → `auth_user.id` | Usuario. |
| `permission_id` | integer | No | FK → `auth_permission.id` | Permiso asignado. |

**Referencia a:**
- `permission_id` → `auth_permission.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).
- `user_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- UNIQUE `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq`: `UNIQUE (user_id, permission_id)`

**Índices:**
- `auth_user_user_permissions_permission_id_1fbb5f2c`: `btree (permission_id)`
- `auth_user_user_permissions_user_id_a95ead1b`: `btree (user_id)`

### `django_admin_log`

Registro de las acciones hechas en el sitio de administración de Django.

Modelo Django: `admin.LogEntry` · 8 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | integer (identidad) | No | PK | Identificador interno (clave primaria). |
| `action_time` | timestamptz | No | — | Fecha y hora de la acción. Por defecto: `now()`. |
| `user_id` | integer | No | FK → `auth_user.id` | Usuario que hizo la acción. |
| `content_type_id` | integer | Sí | FK → `django_content_type.id` | Modelo del objeto afectado. |
| `object_id` | text | Sí | — | Id del objeto afectado. |
| `object_repr` | varchar(200) | No | — | Representación textual del objeto. |
| `action_flag` | smallint | No | — | Tipo de acción hecha en el sitio de administración. Valores: `1` (Añadido), `2` (Modificar), `3` (Borrado). |
| `change_message` | text | No | — | Detalle del cambio. |

**Referencia a:**
- `content_type_id` → `django_content_type.id` (muchos a uno, opcional). Al eliminar: SET_NULL (deja la columna en NULL).
- `user_id` → `auth_user.id` (muchos a uno, obligatoria). Al eliminar: CASCADE (elimina también estos registros).

**Restricciones:**
- CHECK `django_admin_log_action_flag_check`: `CHECK ((action_flag >= 0))`

**Índices:**
- `django_admin_log_content_type_id_c4bce8eb`: `btree (content_type_id)`
- `django_admin_log_user_id_c564eba6`: `btree (user_id)`

### `django_content_type`

Modelos registrados en Django; es la base del sistema de permisos.

Modelo Django: `contenttypes.ContentType` · 3 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | integer (identidad) | No | PK | Identificador interno (clave primaria). |
| `app_label` | varchar(100) | No | — | Aplicación a la que pertenece el modelo. |
| `model` | varchar(100) | No | — | Nombre del modelo, en minúsculas. |

**Referenciada desde:** `auth_permission.content_type_id`, `django_admin_log.content_type_id`.

**Restricciones:**
- UNIQUE `django_content_type_app_label_model_76bd3d3b_uniq`: `UNIQUE (app_label, model)`

### `django_migrations`

Control de qué migraciones se aplicaron a la base de datos.

Tabla propia de Django (sin modelo registrado) · 4 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `id` | bigint (identidad) | No | PK | Identificador interno (clave primaria). |
| `app` | varchar(255) | No | — | Aplicación a la que pertenece la migración. |
| `name` | varchar(255) | No | — | Nombre de la migración. |
| `applied` | timestamptz | No | — | Fecha y hora en que se aplicó. |

### `django_session`

Sesiones de usuario.

Modelo Django: `sessions.Session` · 3 columnas.

| Columna | Tipo | Nulo | Clave | Descripción |
|---|---|---|---|---|
| `session_key` | varchar(40) | No | PK | Clave de la sesión. |
| `session_data` | text | No | — | Datos de la sesión (firmados). |
| `expire_date` | timestamptz | No | — | Fecha y hora de vencimiento de la sesión. |

**Índices:**
- `django_session_expire_date_a5c62663`: `btree (expire_date)`
- `django_session_session_key_c0390e0f_like`: `btree (session_key varchar_pattern_ops)`

## Anexo. Relaciones entre tablas

| Tabla de origen | Columna | Tabla referenciada | Cardinalidad | Obligatoria | Al eliminar |
|---|---|---|---|---|---|
| `auth_group_permissions` | `group_id` | `auth_group.id` | N a 1 | Sí | CASCADE |
| `auth_group_permissions` | `permission_id` | `auth_permission.id` | N a 1 | Sí | CASCADE |
| `auth_permission` | `content_type_id` | `django_content_type.id` | N a 1 | Sí | CASCADE |
| `auth_user_groups` | `group_id` | `auth_group.id` | N a 1 | Sí | CASCADE |
| `auth_user_groups` | `user_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
| `auth_user_user_permissions` | `permission_id` | `auth_permission.id` | N a 1 | Sí | CASCADE |
| `auth_user_user_permissions` | `user_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
| `core_aceptacionpoliticas` | `usuario_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
| `core_actividadagricola` | `insumo_id` | `core_insumo.id` | N a 1 | No | SET_NULL |
| `core_actividadagricola` | `potrero_id` | `core_potrero.id` | N a 1 | Sí | PROTECT |
| `core_actividadagricola` | `temporada_id` | `core_temporadacultivo.id` | N a 1 | No | SET_NULL |
| `core_actividadagricola` | `usuario_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
| `core_agricultor` | `user_id` | `auth_user.id` | 1 a 1 | Sí | CASCADE |
| `core_calculoagricola` | `potrero_id` | `core_potrero.id` | N a 1 | Sí | PROTECT |
| `core_calculoagricola` | `usuario_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
| `core_eventovinculogoogle` | `usuario_id` | `auth_user.id` | N a 1 | No | SET_NULL |
| `core_identidadgoogle` | `usuario_id` | `auth_user.id` | 1 a 1 | Sí | CASCADE |
| `core_insumo` | `cultivo_id` | `core_cultivo.id` | N a 1 | No | SET_NULL |
| `core_insumo` | `tipo_id` | `core_tipoinsumo.id` | N a 1 | Sí | PROTECT |
| `core_insumo` | `zona_id` | `core_zona.id` | N a 1 | No | SET_NULL |
| `core_potrero` | `cultivo_id` | `core_cultivo.id` | N a 1 | No | PROTECT |
| `core_potrero` | `predio_id` | `core_predio.id` | N a 1 | Sí | PROTECT |
| `core_predio` | `propietario_id` | `auth_user.id` | N a 1 | Sí | PROTECT |
| `core_predio` | `zona_id` | `core_zona.id` | N a 1 | No | PROTECT |
| `core_prediohistorial` | `potrero_id` | `core_potrero.id` | N a 1 | No | SET_NULL |
| `core_prediohistorial` | `predio_id` | `core_predio.id` | N a 1 | No | SET_NULL |
| `core_prediohistorial` | `usuario_id` | `auth_user.id` | N a 1 | No | SET_NULL |
| `core_reclamogoogleantiguo` | `usuario_id` | `auth_user.id` | 1 a 1 | Sí | CASCADE |
| `core_referenciaagronomica` | `cultivo_id` | `core_cultivo.id` | N a 1 | Sí | PROTECT |
| `core_referenciaagronomica` | `zona_id` | `core_zona.id` | N a 1 | Sí | PROTECT |
| `core_registrolistasag` | `insumo_id` | `core_insumo.id` | 1 a 1 | Sí | PROTECT |
| `core_registroplaguicidasag` | `insumo_id` | `core_insumo.id` | 1 a 1 | Sí | PROTECT |
| `core_temporadacultivo` | `cultivo_id` | `core_cultivo.id` | N a 1 | Sí | PROTECT |
| `core_temporadacultivo` | `potrero_id` | `core_potrero.id` | N a 1 | Sí | PROTECT |
| `core_variedadsag` | `cultivo_id` | `core_cultivo.id` | N a 1 | Sí | CASCADE |
| `django_admin_log` | `content_type_id` | `django_content_type.id` | N a 1 | No | SET_NULL |
| `django_admin_log` | `user_id` | `auth_user.id` | N a 1 | Sí | CASCADE |
