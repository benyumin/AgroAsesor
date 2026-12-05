#!/usr/bin/env python3
"""Genera las evidencias de la base de datos de AgroAsesor.

Parte de una base PostgreSQL VACÍA a la que ya se le aplicaron las migraciones
(``python manage.py migrate``) y escribe, en la carpeta de salida:

* ``Diccionario_de_Datos.md``         tablas, columnas, tipos, claves, restricciones e índices
* ``Historial_de_Migraciones.md``     qué hizo cada migración de la aplicación ``core``
* ``Esquema_PostgreSQL.sql``          DDL del esquema (``pg_dump --schema-only``)
* ``Modelo_Entidad_Relacion.*``       diagrama general (PNG y SVG, Graphviz)
* ``Modelo_Entidad_Relacion_completo.*``  diagrama con todas las columnas (PNG, SVG y PDF)

Los tipos, claves, restricciones e índices salen del catálogo de PostgreSQL; las descripciones,
valores permitidos y valores por defecto, de los modelos de Django y del glosario de este archivo.

Uso, desde la carpeta de la aplicación (donde está ``manage.py``):

    DATABASE_URL=postgresql://usuario:clave@localhost:5432/base_temporal \\
        python "../Base de datos/Herramientas/generar_evidencias_bd.py" --migrar --sin-ssl

Con ``--migrar`` aplica las migraciones, pero SOLO si la base está vacía (se niega si ya tiene tablas). Sin esa opción
solo lee el esquema de una base ya migrada. Nunca lee datos de las tablas. Úsalo con una base temporal, no con producción.
``--sin-ssl`` quita ``sslmode=require`` (``settings.py`` lo exige para cualquier PostgreSQL) para una base local sin SSL.
Necesita Graphviz (``dot``) y ``pg_dump`` en el PATH.
"""

import argparse
import datetime
import html
import importlib
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AgroAsesor.settings")

# --------------------------------------------------------------------------------------------------
# Dominios (agrupan las tablas en el diccionario y en el diagrama)
# --------------------------------------------------------------------------------------------------
DOMINIOS = [
    ("Cuentas y acceso", "#1f5f8b", [
        "auth_user", "core_agricultor", "core_aceptacionpoliticas", "core_identidadgoogle",
        "core_reclamogoogleantiguo", "core_eventovinculogoogle"]),
    ("Predios y potreros", "#2e7d32", [
        "core_predio", "core_potrero", "core_prediohistorial"]),
    ("Temporadas, labores y cálculos", "#a15c00", [
        "core_temporadacultivo", "core_actividadagricola", "core_calculoagricola"]),
    ("Catálogo agrícola", "#6a1b9a", [
        "core_zona", "core_cultivo", "core_referenciaagronomica", "core_tipoinsumo", "core_insumo"]),
    ("Registros oficiales del SAG", "#00796b", [
        "core_registrolistasag", "core_registroplaguicidasag", "core_variedadsag"]),
    ("Sistema", "#546e7a", ["core_cachecompartida"]),
    ("Tablas internas de Django", "#757575", [
        "auth_group", "auth_permission", "auth_group_permissions", "auth_user_groups",
        "auth_user_user_permissions", "django_admin_log", "django_content_type", "django_migrations",
        "django_session"]),
]

# --------------------------------------------------------------------------------------------------
# Glosario: «## tabla | descripción» y luego «columna: descripción»
# --------------------------------------------------------------------------------------------------
GLOSARIO = """
## core_zona | Zonas de referencia del catálogo, a las que se asocian predios, insumos y fichas agronómicas.
nombre: Nombre de la zona (único).
descripcion: Descripción de la zona.
activo: Indica si la zona está disponible.

## core_cultivo | Cultivos del catálogo agrícola. El rendimiento y la densidad de siembra solo se cargan cuando existe una fuente verificada.
nombre: Nombre del cultivo (único).
descripcion: Descripción del cultivo.
rendimiento_ton_ha: Rendimiento de referencia, en toneladas por hectárea.
densidad_siembra: Densidad de siembra de referencia.
unidad_siembra: Unidad de la densidad de siembra.
activo: Indica si el cultivo se ofrece en el catálogo.
densidad_fuente: Fuente de la densidad de siembra.
densidad_url: Enlace a la fuente de la densidad de siembra.
densidad_verificada: Fecha en que se verificó la densidad de siembra.
rendimiento_fuente: Fuente del rendimiento.
rendimiento_url: Enlace a la fuente del rendimiento.
rendimiento_verificado: Fecha en que se verificó el rendimiento.

## core_referenciaagronomica | Ficha agronómica de un cultivo para una zona (y, opcionalmente, variedad y año): ventanas de siembra y cosecha, duración del ciclo, requerimientos, plagas y enfermedades, siempre con su fuente.
cultivo_id: Cultivo al que corresponde la ficha.
zona_id: Zona a la que aplica la ficha.
anio_referencia: Año de la referencia; vacío para una ventana recurrente anual.
variedad: Variedad a la que aplica.
nombre_cientifico: Nombre científico.
familia_botanica: Familia botánica.
tipo_cultivo: Tipo de cultivo.
condicion_siembra: Condiciones de siembra.
requerimientos: Requerimientos del cultivo.
profundidad_siembra: Profundidad de siembra.
etapas_fenologicas: Etapas fenológicas.
condiciones_crecimiento: Condiciones de crecimiento.
manejo_general: Manejo general del cultivo.
indicadores_madurez: Indicadores de madurez.
consideraciones_cosecha: Consideraciones para la cosecha.
plagas: Plagas asociadas al cultivo.
enfermedades: Enfermedades asociadas al cultivo.
malezas: Malezas asociadas al cultivo.
manejo_integrado: Manejo integrado de plagas, enfermedades y malezas.
siembra_inicio_mes: Mes de inicio de la ventana de siembra.
siembra_inicio_dia: Día de inicio de la ventana de siembra.
siembra_fin_mes: Mes de término de la ventana de siembra.
siembra_fin_dia: Día de término de la ventana de siembra.
cosecha_inicio_mes: Mes de inicio de la ventana de cosecha.
cosecha_inicio_dia: Día de inicio de la ventana de cosecha.
cosecha_fin_mes: Mes de término de la ventana de cosecha.
cosecha_fin_dia: Día de término de la ventana de cosecha.
duracion_ciclo_dias: Duración del ciclo del cultivo, en días.
rendimiento_ton_ha: Rendimiento de referencia, en toneladas por hectárea.
institucion_fuente: Institución que publica la fuente.
documento_fuente: Documento de donde sale el dato.
url_fuente: Enlace a la fuente.
fecha_consulta_fuente: Fecha en que se consultó la fuente.
estado: Estado de la ficha en el proceso de revisión.

## core_tipoinsumo | Tipos de insumo del catálogo (por ejemplo semillas, fertilizantes y plaguicidas).
nombre: Nombre del tipo de insumo (único).

## core_insumo | Insumos agrícolas del catálogo (semillas, fertilizantes y plaguicidas), con dosis, fabricante, ingrediente activo, número SAG, carencia, reingreso y estado de verificación de la información.
tipo_id: Tipo de insumo.
cultivo_id: Cultivo específico del insumo (opcional).
zona_id: Zona a la que aplica el insumo (opcional).
nombre: Nombre comercial del insumo.
descripcion: Descripción del insumo.
dosis_hectarea: Dosis por hectárea; solo se carga cuando hay fuente verificada.
unidad_dosis: Unidad de la dosis por hectárea.
dosis_maxima_hectarea: Dosis máxima por hectárea.
unidad_dosis_maxima: Unidad de la dosis máxima.
vigente: Indica si el insumo sigue vigente en el catálogo.
fabricante: Fabricante o titular del producto.
estado_verificacion: Estado de verificación de la información del insumo.
fuente_nombre: Nombre de la fuente de los datos.
fuente_url: Enlace a la fuente de los datos.
fecha_verificacion: Fecha de la última verificación.
dosis_verificada: Indica si la dosis fue verificada con la etiqueta o una fuente oficial.
dosis_fuente: Fuente de la dosis.
etiqueta_url: Enlace a la etiqueta del producto.
hoja_seguridad_url: Enlace a la hoja de seguridad.
ingrediente_activo: Ingrediente(s) activo(s).
concentracion: Concentración del ingrediente activo.
formulacion: Formulación del producto.
numero_autorizacion_sag: Número de registro o autorización del SAG.
cultivos_autorizados: Cultivos autorizados en la etiqueta (lista JSON).
objetivos_control: Plagas o malezas objetivo del producto (lista JSON).
periodo_carencia: Período de carencia indicado en la etiqueta.
tiempo_reingreso: Tiempo de reingreso al cultivo tras aplicar.
modo_aplicacion: Modo de aplicación.
restricciones: Restricciones de uso.
precauciones_ambientales: Precauciones ambientales.
advertencia_polinizadores: Advertencia para polinizadores.
presentacion_cantidad: Cantidad por envase.
presentacion_unidad: Unidad de la presentación.
composicion_nutricional: Composición nutricional declarada.
nitrogeno_pct: Nitrógeno (N), en porcentaje.
fosforo_p2o5_pct: Fósforo (P₂O₅), en porcentaje.
potasio_k2o_pct: Potasio (K₂O), en porcentaje.
variedad_semilla: Variedad de la semilla.
tipo_semilla: Tipo de semilla.
plantas_objetivo_m2: Plantas objetivo por metro cuadrado.
peso_mil_semillas_g: Peso de mil semillas, en gramos.
germinacion_pct: Germinación, en porcentaje.
pureza_pct: Pureza, en porcentaje.
vigencia_desde: Fecha desde la que el producto está vigente (vacía si no se informa).
vigencia_hasta: Fecha hasta la que el producto está vigente (vacía si no vence).

## core_registrolistasag | Procedencia de un insumo en la «Lista de fertilizantes y bioestimulantes autorizados para agricultura orgánica» del SAG: una fila por insumo importado, con el archivo y la fecha de la lista.
insumo_id: Insumo al que corresponde el registro (uno a uno).
clave: Huella del nombre, fabricante y sustancia normalizados; identifica el registro entre versiones de la lista (único).
numero_lista: Número («N°») del producto en el archivo; es solo la posición y cambia entre versiones.
nombre_comercial: Nombre comercial del producto.
sustancia_activa: Sustancia activa o composición declarada.
fabricante: Fabricante.
funcion: Función declarada del producto.
clasificacion: Clasificación del producto.
fecha_autorizacion: Fecha de autorización.
observaciones: Observaciones del archivo.
fecha_lista: Fecha de actualización de la lista.
archivo_fuente: Nombre del archivo importado.
url_fuente: Enlace al archivo del SAG.
en_lista_vigente: Falso si el producto ya no aparece en la última lista importada (el registro no se borra).
insumo_creado_por_importacion: Falso cuando el registro se vinculó a un insumo que el administrador ya tenía en el catálogo.
importado: Fecha y hora de la primera importación.
actualizado: Fecha y hora de la última actualización.

## core_registroplaguicidasag | Procedencia de un insumo en la «Planilla general de plaguicidas vigentes» del SAG: una fila por plaguicida importado.
insumo_id: Insumo al que corresponde el registro (uno a uno).
numero_sag: Número de registro SAG (único).
nombre_comercial: Nombre comercial del producto.
titular: Titular del registro.
sustancias_activas: Sustancias activas.
concentracion: Concentración.
aptitud: Aptitud (uso declarado) del producto en la planilla.
formulacion: Formulación.
anio_primera_autorizacion: Año de la primera autorización.
anio_vencimiento: Año de vencimiento de la autorización.
fecha_planilla: Fecha de la planilla de vigentes del SAG.
archivo_fuente: Nombre del archivo importado.
url_fuente: Enlace al archivo del SAG.
en_planilla_vigente: Falso si el producto ya no aparece en la última planilla importada (el registro no se borra).
insumo_creado_por_importacion: Falso cuando el registro se vinculó a un insumo que el administrador ya tenía (mismo número SAG).
importado: Fecha y hora de la primera importación.
actualizado: Fecha y hora de la última actualización.

## core_variedadsag | Variedades del «Registro de variedades aptas para certificación» del SAG, ligadas a un cultivo del catálogo.
cultivo_id: Cultivo del catálogo al que pertenece la variedad.
especie: Especie según el registro.
nombre_cientifico: Nombre científico.
variedad: Nombre de la variedad.
mantenedor: Mantenedor (titular) de la variedad.
registro: Tipo de registro de la variedad.
actualizacion: Actualización declarada en la hoja del archivo (por ejemplo «ABRIL 2026»).
archivo_fuente: Nombre del archivo importado.
url_fuente: Enlace al archivo del SAG.
en_registro_vigente: Falso si la variedad ya no aparece en el último registro importado.
importado: Fecha y hora de la primera importación.
actualizado: Fecha y hora de la última actualización.

## core_agricultor | Ficha del agricultor: datos que la cuenta de Django no tiene (teléfono y comuna). El nombre y el correo viven en `auth_user`.
user_id: Cuenta de usuario a la que pertenece la ficha (una ficha por cuenta).
telefono: Teléfono de contacto.
comuna: Comuna del agricultor.

## core_aceptacionpoliticas | Registro de la aceptación de las políticas de uso y privacidad de cada usuario, con la versión aceptada y la fecha.
usuario_id: Usuario que aceptó las políticas.
version: Versión de las políticas aceptadas.
aceptada_en: Fecha y hora de la aceptación.

## core_identidadgoogle | Vínculo permanente entre una cuenta de AgroAsesor y una cuenta de Google, por el identificador `sub` de Google.
usuario_id: Cuenta de AgroAsesor vinculada (una cuenta de Google por usuario).
sub: Identificador permanente de la cuenta de Google (único).
correo: Último correo informado por Google (solo informativo).
metodo: Cómo se creó el vínculo.
vinculada_en: Fecha y hora en que se vinculó.
ultimo_acceso: Último inicio de sesión con Google.

## core_reclamogoogleantiguo | Lista cerrada de cuentas creadas con Google antes de guardar el `sub` (migración 0028); permite reconocerlas una sola vez.
usuario_id: Cuenta antigua que se puede reclamar (una por usuario).
correo: Correo de la cuenta cuando se creó la lista.
registrado_en: Fecha y hora en que se agregó a la lista.
usado_en: Fecha y hora en que se usó el reclamo; vacío mientras no se use.
usado_sub: Identificador `sub` de Google con el que se reclamó.

## core_eventovinculogoogle | Auditoría de vinculaciones, reclamaciones y confirmaciones con Google. No guarda correos y sobrevive aunque se elimine la cuenta.
usuario_id: Cuenta asociada; queda vacía si la cuenta se elimina.
usuario_ref: Id de la cuenta, conservado aunque ésta se elimine.
tipo: Tipo de evento.
detalle: Detalle breve del evento.
sub: Identificador de Google involucrado.
creado: Fecha y hora del evento.

## core_predio | Predio (campo) de un agricultor: nombre, ubicación, superficie, coordenadas y polígono dibujado en el mapa. Se archiva en lugar de borrarse.
propietario_id: Usuario dueño del predio.
zona_id: Zona del catálogo a la que pertenece el predio (opcional).
nombre: Nombre del predio.
ubicacion: Ubicación o referencia del predio.
superficie_ha: Superficie, en hectáreas (mayor que cero).
latitud: Latitud del centro del predio.
longitud: Longitud del centro del predio.
geojson: Polígono del predio dibujado en el mapa (GeoJSON).
descripcion: Descripción del predio.
observaciones: Observaciones del predio.
archivado_en: Fecha y hora en que se archivó; vacío si está en uso.

## core_prediohistorial | Historial de cambios de predios y potreros (creación, edición, perímetro, superficie, cultivo asignado, archivado, restauración y eliminación). Se conserva aunque el predio o el potrero se eliminen.
predio_id: Predio afectado; queda vacío si el predio se elimina.
potrero_id: Potrero afectado, si corresponde; queda vacío si el potrero se elimina.
usuario_id: Usuario que hizo el cambio; queda vacío si la cuenta se elimina.
accion: Acción registrada.
resumen: Resumen legible del cambio.
superficie_anterior_ha: Superficie antes del cambio, en hectáreas.
superficie_nueva_ha: Superficie después del cambio, en hectáreas.
creado: Fecha y hora del cambio.

## core_potrero | Potrero (subdivisión de un predio) con su cultivo, variedad, fechas de siembra y cosecha, superficie, perímetro y polígono. Se archiva en lugar de borrarse.
predio_id: Predio al que pertenece el potrero.
cultivo_id: Cultivo del potrero (opcional).
nombre: Nombre del potrero.
variedad: Variedad sembrada.
fecha_siembra: Fecha de siembra.
fecha_cosecha: Fecha de cosecha.
superficie_ha: Superficie, en hectáreas (mayor que cero).
perimetro: Puntos del perímetro del potrero (lista JSON).
latitud: Latitud del centro del potrero.
longitud: Longitud del centro del potrero.
geojson: Polígono del potrero dibujado en el mapa (GeoJSON).
archivado_en: Fecha y hora en que se archivó; vacío si está en uso.

## core_temporadacultivo | Temporada de cultivo de un potrero: cultivo, variedad, temporada agrícola, fechas de siembra y cosecha y estado.
potrero_id: Potrero de la temporada.
cultivo_id: Cultivo de la temporada.
variedad: Variedad.
temporada_agricola: Temporada agrícola, en formato AAAA-AAAA (por ejemplo 2026-2027).
fecha_siembra: Fecha de siembra.
fecha_cosecha: Fecha de cosecha.
estado: Estado de la temporada.
observaciones: Observaciones de la temporada.

## core_actividadagricola | Labores agrícolas programadas y realizadas por potrero, con el registro de aplicación del cuaderno de campo (qué se aplicó, cuánto, dónde y quién).
usuario_id: Usuario dueño de la labor.
potrero_id: Potrero donde se realiza la labor.
temporada_id: Temporada de cultivo asociada (opcional).
insumo_id: Insumo del catálogo aplicado (opcional).
insumo_otro: Insumo aplicado que no está en el catálogo (texto libre).
nombre: Nombre de la labor.
tipo: Tipo de labor.
fecha_programada: Fecha programada.
fecha_realizada: Fecha en que se realizó.
estado: Estado de la labor.
prioridad: Prioridad de la labor.
objetivo: Objetivo de la labor.
responsable: Persona responsable.
dosis: Dosis aplicada.
unidad_dosis: Unidad de la dosis aplicada.
superficie_ha: Superficie tratada, en hectáreas.
condiciones_clima: Condiciones del clima al aplicar.
observaciones: Observaciones de la labor.

## core_calculoagricola | Cálculos de las calculadoras guardados por el agricultor (dosis, cobertura, población de semillas, nutrición de fertilizantes y rendimiento), con su entrada y su resultado.
usuario_id: Usuario que guardó el cálculo.
potrero_id: Potrero para el que se hizo el cálculo.
operacion: Tipo de cálculo realizado.
entrada: Datos de entrada del cálculo (JSON).
resultado: Resultado del cálculo (JSON).

## core_cachecompartida | Caché compartida entre las instancias del servidor (en Vercel cada instancia tiene su propia memoria): JSON firmado con vencimiento.
clave: Clave de la entrada (única).
carga: Contenido guardado (JSON en texto).
firma: Firma HMAC-SHA256 de la entrada; una fila con firma inválida se ignora.
obtenido_en: Fecha y hora en que se obtuvo el dato.
vence_en: Fecha y hora de vencimiento de la entrada.

## auth_user | Cuentas de usuario del sistema (modelo `User` de Django). Los datos propios del agricultor están en `core_agricultor`.
id: Identificador interno de la cuenta.
password: Contraseña guardada como hash (nunca en texto plano).
last_login: Último inicio de sesión.
is_superuser: Indica si la cuenta tiene todos los permisos.
username: Nombre de usuario (único).
first_name: Nombres.
last_name: Apellidos.
email: Correo electrónico.
is_staff: Indica si la cuenta puede entrar a las vistas de administración.
is_active: Indica si la cuenta está activa (las inactivas no pueden iniciar sesión).
date_joined: Fecha de registro de la cuenta.

## auth_group | Grupos de usuarios del sistema de permisos de Django.
name: Nombre del grupo (único).

## auth_permission | Permisos de Django (agregar, cambiar, eliminar y ver cada modelo).
name: Nombre legible del permiso.
content_type_id: Modelo al que aplica el permiso.
codename: Código del permiso.

## auth_group_permissions | Permisos asignados a cada grupo (tabla intermedia).
group_id: Grupo.
permission_id: Permiso asignado al grupo.

## auth_user_groups | Grupos a los que pertenece cada usuario (tabla intermedia).
user_id: Usuario.
group_id: Grupo al que pertenece.

## auth_user_user_permissions | Permisos asignados directamente a cada usuario (tabla intermedia).
user_id: Usuario.
permission_id: Permiso asignado.

## django_admin_log | Registro de las acciones hechas en el sitio de administración de Django.
action_time: Fecha y hora de la acción.
object_id: Id del objeto afectado.
object_repr: Representación textual del objeto.
action_flag: Tipo de acción hecha en el sitio de administración.
change_message: Detalle del cambio.
content_type_id: Modelo del objeto afectado.
user_id: Usuario que hizo la acción.

## django_content_type | Modelos registrados en Django; es la base del sistema de permisos.
app_label: Aplicación a la que pertenece el modelo.
model: Nombre del modelo, en minúsculas.

## django_migrations | Control de qué migraciones se aplicaron a la base de datos.
app: Aplicación a la que pertenece la migración.
name: Nombre de la migración.
applied: Fecha y hora en que se aplicó.

## django_session | Sesiones de usuario.
session_key: Clave de la sesión.
session_data: Datos de la sesión (firmados).
expire_date: Fecha y hora de vencimiento de la sesión.
"""

GENERICAS = {
    "id": "Identificador interno (clave primaria).",
    "creado": "Fecha y hora de creación.",
    "actualizado": "Fecha y hora de la última modificación.",
}

ON_DELETE = {
    "PROTECT": "PROTECT (impide eliminar el registro referenciado)",
    "CASCADE": "CASCADE (elimina también estos registros)",
    "SET_NULL": "SET_NULL (deja la columna en NULL)",
    "DO_NOTHING": "DO_NOTHING (no hace nada)",
    "RESTRICT": "RESTRICT (impide eliminar el registro referenciado)",
}


def leer_glosario(texto):
    tablas, columnas, actual = {}, {}, None
    for linea in texto.strip().splitlines():
        if not linea.strip():
            continue
        if linea.startswith("## "):
            actual, descripcion = [p.strip() for p in linea[3:].split("|", 1)]
            tablas[actual] = descripcion
        else:
            columna, descripcion = [p.strip() for p in linea.split(":", 1)]
            columnas[(actual, columna)] = descripcion
    return tablas, columnas


# --------------------------------------------------------------------------------------------------
# Lectura del esquema real (catálogo de PostgreSQL)
# --------------------------------------------------------------------------------------------------
def consultar(cur, sql):
    cur.execute(sql)
    return cur.fetchall()


def leer_esquema(cur):
    esquema = {"columnas": defaultdict(list), "restricciones": defaultdict(list), "fks": [], "indices": defaultdict(list)}
    esquema["tablas"] = [r[0] for r in consultar(cur, "select relname from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r' order by 1")]
    for tabla, nombre, tipo, nulo, identidad in consultar(cur, """
            select c.relname, a.attname, format_type(a.atttypid, a.atttypmod), not a.attnotnull, a.attidentity <> ''
            from pg_attribute a join pg_class c on c.oid = a.attrelid
            where c.relnamespace = 'public'::regnamespace and c.relkind = 'r' and a.attnum > 0 and not a.attisdropped
            order by c.relname, a.attnum"""):
        esquema["columnas"][tabla].append({"nombre": nombre, "tipo": tipo, "nulo": nulo, "identidad": identidad})
    for tabla, nombre, tipo, definicion, columnas in consultar(cur, """
            select c.relname, con.conname, con.contype::text, pg_get_constraintdef(con.oid),
                   (select array_agg(a.attname::text order by k.ord) from unnest(con.conkey) with ordinality as k(attnum, ord)
                      join pg_attribute a on a.attrelid = con.conrelid and a.attnum = k.attnum)
            from pg_constraint con join pg_class c on c.oid = con.conrelid
            where con.connamespace = 'public'::regnamespace and c.relkind = 'r'
            order by c.relname, con.contype, con.conname"""):
        esquema["restricciones"][tabla].append({"nombre": nombre, "tipo": tipo, "definicion": definicion, "columnas": columnas or []})
    for fila in consultar(cur, """
            select c.relname, a.attname, rc.relname, ra.attname, con.conname, con.condeferrable, con.condeferred, con.confdeltype::text
            from pg_constraint con
            join pg_class c on c.oid = con.conrelid join pg_class rc on rc.oid = con.confrelid
            join pg_attribute a on a.attrelid = con.conrelid and a.attnum = con.conkey[1]
            join pg_attribute ra on ra.attrelid = con.confrelid and ra.attnum = con.confkey[1]
            where con.contype = 'f' and con.connamespace = 'public'::regnamespace
            order by c.relname, a.attname"""):
        esquema["fks"].append(dict(zip(
            ["origen", "columna", "destino", "col_destino", "nombre", "diferible", "diferida", "accion_bd"], fila)))
    for tabla, nombre, definicion in consultar(cur, "select tablename, indexname, indexdef from pg_indexes where schemaname = 'public' order by tablename, indexname"):
        esquema["indices"][tabla].append({"nombre": nombre, "definicion": definicion})
    return esquema


def tipo_corto(tipo):
    return (tipo.replace("character varying", "varchar").replace("timestamp with time zone", "timestamptz")
            .replace("timestamp without time zone", "timestamp"))


# --------------------------------------------------------------------------------------------------
# Información de los modelos de Django (descripciones, valores permitidos, por defecto, on_delete)
# --------------------------------------------------------------------------------------------------
def leer_modelos():
    from django.apps import apps
    return {m._meta.db_table: m for m in apps.get_models(include_auto_created=True)}


def valores_permitidos(campo):
    if not campo or not campo.choices:
        return None
    partes = []
    for valor, etiqueta in campo.choices:
        valor, etiqueta = str(getattr(valor, "value", valor)), str(etiqueta)
        partes.append(f"`{valor}`" if etiqueta.lower() == valor.lower() else f"`{valor}` ({etiqueta})")
    return ", ".join(partes)


def valor_por_defecto(campo):
    if not campo or not campo.has_default():
        return None
    d = campo.default
    if callable(d):
        return {"list": "[]", "dict": "{}"}.get(getattr(d, "__name__", ""), f"{getattr(d, '__name__', 'función')}()")
    return repr(getattr(d, "value", d))


# --------------------------------------------------------------------------------------------------
# Modelo de datos intermedio: todo lo que necesitan el diccionario y el diagrama
# --------------------------------------------------------------------------------------------------
def armar(esquema, modelos, glosario_tablas, glosario_cols):
    info = {}
    fks_por_origen = defaultdict(dict)
    for fk in esquema["fks"]:
        fks_por_origen[fk["origen"]][fk["columna"]] = fk
    for tabla in esquema["tablas"]:
        modelo = modelos.get(tabla)
        campos = {f.column: f for f in modelo._meta.concrete_fields} if modelo else {}
        cols = {c["nombre"]: c for c in esquema["columnas"][tabla]}
        orden = [c for c in campos if c in cols] + [c for c in cols if c not in campos]
        pk = [c for r in esquema["restricciones"][tabla] if r["tipo"] == "p" for c in r["columnas"]]
        unicas = {r["columnas"][0] for r in esquema["restricciones"][tabla] if r["tipo"] == "u" and len(r["columnas"]) == 1}
        info[tabla] = {"modelo": modelo, "campos": campos, "cols": cols, "orden": orden, "pk": pk, "unicas": unicas,
                       "fks": fks_por_origen[tabla]}
    for fk in esquema["fks"]:
        origen = info[fk["origen"]]
        campo = origen["campos"].get(fk["columna"])
        fk["on_delete"] = campo.remote_field.on_delete.__name__ if campo is not None and campo.remote_field else None
        fk["obligatoria"] = not origen["cols"][fk["columna"]]["nulo"]
        fk["unica"] = fk["columna"] in origen["unicas"]
    return info


def descripcion_columna(tabla, columna, info, glosario_cols, avisos):
    campo = info[tabla]["campos"].get(columna)
    texto = glosario_cols.get((tabla, columna)) or GENERICAS.get(columna)
    if not texto:
        avisos.append(f"{tabla}.{columna}")
        texto = "—"
    extras = []
    valores = valores_permitidos(campo)
    if valores:
        extras.append(f"Valores: {valores}.")
    defecto = valor_por_defecto(campo)
    if defecto is not None:
        extras.append(f"Por defecto: `{defecto}`.")
    return " ".join([texto] + extras)


def clave_columna(tabla, columna, info):
    marcas = []
    if columna in info[tabla]["pk"]:
        marcas.append("PK")
    fk = info[tabla]["fks"].get(columna)
    if fk:
        marcas.append(f"FK → `{fk['destino']}.{fk['col_destino']}`")
    if columna in info[tabla]["unicas"] and columna not in info[tabla]["pk"]:
        marcas.append("UQ")
    return ", ".join(marcas) or "—"


def esc(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


def dominios_efectivos(tablas):
    """DOMINIOS más, si hay tablas nuevas que aún no están en la lista, un grupo «Otras tablas»."""
    conocidas = {t for _, _, ts in DOMINIOS for t in ts}
    otras = [t for t in tablas if t not in conocidas]
    return DOMINIOS + ([("Otras tablas", "#8d6e63", otras)] if otras else [])


# --------------------------------------------------------------------------------------------------
# Diccionario de datos
# --------------------------------------------------------------------------------------------------
def escribir_diccionario(ruta, esquema, info, glosario_tablas, glosario_cols, version_pg, fecha, n_migraciones, ultima):
    avisos = []
    L = []
    n_tablas = len(esquema["tablas"])
    n_cols = sum(len(c) for c in esquema["columnas"].values())
    n_core = [t for t in esquema["tablas"] if t.startswith("core_")]
    L += [
        "# Diccionario de datos — AgroAsesor", "",
        f"Base de datos relacional de AgroAsesor (PostgreSQL en producción, accedida con el ORM de Django). Documento generado el {fecha}.", "",
        f"Se obtuvo aplicando las {n_migraciones} migraciones de la aplicación (`core`, hasta la {ultima[:4]}) más las de Django sobre un {version_pg} vacío. "
        "Los **tipos, nulabilidad, claves, restricciones e índices** son los reales de PostgreSQL; las **descripciones, "
        "valores permitidos y valores por defecto** vienen de los modelos de Django (`core/models/`). No contiene datos de usuarios.", "",
        f"**Resumen:** {n_tablas} tablas ({len(n_core)} propias `core_*` y {n_tablas - len(n_core)} de Django), {n_cols} columnas, "
        f"{len(esquema['fks'])} claves foráneas.", "",
        "## Cómo leer este documento", "",
        "- **Tipo:** tipo de PostgreSQL (`varchar` = texto con largo máximo, `timestamptz` = fecha y hora con zona horaria, "
        "`numeric(p,s)` = decimal exacto con *p* dígitos y *s* decimales, `jsonb` = JSON).",
        "- **Nulo:** «Sí» si la columna admite NULL.",
        "- **Clave:** `PK` clave primaria, `FK → tabla.columna` clave foránea, `UQ` valor único.",
        "- **Por defecto** es el valor que pone la aplicación (Django), no la base de datos: las columnas no tienen `DEFAULT` en PostgreSQL.",
        "- **Al eliminar:** Django aplica el comportamiento de borrado en la aplicación. En la base, todas las claves foráneas son "
        "`NO ACTION` y `DEFERRABLE INITIALLY DEFERRED`. `PROTECT` impide borrar el registro referenciado, `CASCADE` borra también "
        "los dependientes y `SET_NULL` deja la columna en NULL.", "",
        "## Índice de tablas", "",
        "| Tabla | Dominio | Columnas | Descripción |", "|---|---|---|---|",
    ]
    doms = dominios_efectivos(esquema["tablas"])
    nombre_dominio = {t: n for n, _, ts in doms for t in ts}
    for t in [t for _, _, ts in doms for t in ts if t in info]:
        L.append(f"| [`{t}`](#{t}) | {nombre_dominio[t]} | {len(info[t]['orden'])} | {esc(glosario_tablas.get(t, ''))} |")
    L.append("")

    entrantes = defaultdict(list)
    for fk in esquema["fks"]:
        entrantes[fk["destino"]].append(fk)

    for n, (dominio, _, tablas) in enumerate(doms, 1):
        L += [f"## {n}. {dominio}", ""]
        for t in tablas:
            if t not in info:
                continue
            d = info[t]
            modelo = d["modelo"]
            cabecera = f"Modelo Django: `{modelo._meta.app_label}.{modelo.__name__}`" if modelo else "Tabla propia de Django (sin modelo registrado)"
            L += [f"### `{t}`", "", glosario_tablas.get(t, ""), "", f"{cabecera} · {len(d['orden'])} columnas.", "",
                  "| Columna | Tipo | Nulo | Clave | Descripción |", "|---|---|---|---|---|"]
            for c in d["orden"]:
                col = d["cols"][c]
                tipo = tipo_corto(col["tipo"]) + (" (identidad)" if col["identidad"] else "")
                L.append(f"| `{c}` | {tipo} | {'Sí' if col['nulo'] else 'No'} | {esc(clave_columna(t, c, info))} | "
                         f"{esc(descripcion_columna(t, c, info, glosario_cols, avisos))} |")
            L.append("")
            if d["fks"]:
                L.append("**Referencia a:**")
                for c, fk in d["fks"].items():
                    cardinal = "uno a uno" if fk["unica"] else "muchos a uno"
                    oblig = "obligatoria" if fk["obligatoria"] else "opcional"
                    borrar = ON_DELETE.get(fk["on_delete"] or "", fk["on_delete"] or "—")
                    L.append(f"- `{c}` → `{fk['destino']}.{fk['col_destino']}` ({cardinal}, {oblig}). Al eliminar: {borrar}.")
                L.append("")
            if entrantes.get(t):
                L.append("**Referenciada desde:** " + ", ".join(f"`{fk['origen']}.{fk['columna']}`" for fk in entrantes[t]) + ".")
                L.append("")
            extras = [r for r in esquema["restricciones"][t] if r["tipo"] == "c" or (r["tipo"] == "u" and len(r["columnas"]) > 1)]
            if extras:
                L.append("**Restricciones:**")
                for r in extras:
                    tipo = "CHECK" if r["tipo"] == "c" else "UNIQUE"
                    L.append(f"- {tipo} `{r['nombre']}`: `{esc(r['definicion'])}`")
                L.append("")
            nombres_restr = {r["nombre"] for r in esquema["restricciones"][t] if r["tipo"] in ("p", "u")}
            indices = [i for i in esquema["indices"][t] if i["nombre"] not in nombres_restr]
            if indices:
                L.append("**Índices:**")
                for i in indices:
                    m = re.search(r"CREATE (UNIQUE )?INDEX \S+ ON \S+ USING (\w+) \((.*?)\)(?: WHERE (.*))?$", i["definicion"])
                    if m:
                        unico, metodo, columnas, donde = m.groups()
                        detalle = f"{'UNIQUE ' if unico else ''}{metodo} ({columnas})" + (f" WHERE {donde}" if donde else "")
                    else:
                        detalle = i["definicion"]
                    L.append(f"- `{i['nombre']}`: `{esc(detalle)}`")
                L.append("")
    if avisos:
        print("AVISO: columnas sin descripción:", ", ".join(avisos), file=sys.stderr)

    # Apéndice: todas las relaciones
    L += ["## Anexo. Relaciones entre tablas", "",
          "| Tabla de origen | Columna | Tabla referenciada | Cardinalidad | Obligatoria | Al eliminar |", "|---|---|---|---|---|---|"]
    for fk in esquema["fks"]:
        L.append(f"| `{fk['origen']}` | `{fk['columna']}` | `{fk['destino']}.{fk['col_destino']}` | "
                 f"{'1 a 1' if fk['unica'] else 'N a 1'} | {'Sí' if fk['obligatoria'] else 'No'} | {esc(fk['on_delete'] or '—')} |")
    L.append("")
    Path(ruta).write_text("\n".join(L), encoding="utf-8")
    return avisos


# --------------------------------------------------------------------------------------------------
# Historial de migraciones
# --------------------------------------------------------------------------------------------------
def lista_corta(items, maximo=7):
    items = [f"`{i}`" for i in items]
    return ", ".join(items[:maximo]) + (f" y {len(items) - maximo} más" if len(items) > maximo else "")


# Funciones de datos de las migraciones que no traen docstring: qué hacen, según su nombre.
FUNCIONES_SIN_DOCSTRING = {
    "copy_plot_perimeters_to_geojson": "copia el perímetro de cada potrero al campo GeoJSON",
    "close_existing_polygon_rings": "cierra los anillos de los polígonos ya guardados",
    "crear_lista": "crea la lista cerrada de cuentas de Google antiguas",
}


def primera_frase(texto, largo=170):
    texto = " ".join((texto or "").split())
    frase = texto.split(". ")[0].rstrip(".")
    return frase if len(frase) <= largo else frase[: largo - 1].rstrip() + "…"


def resumir_migracion(migracion):
    crea, borra, agrega, quita, cambia, renombra = [], [], [], [], [], []
    restr_mas, restr_menos, idx_mas, idx_menos, ajustes, funciones = [], [], [], [], [], []
    for op in migracion.operations:
        nombre = type(op).__name__
        if nombre == "CreateModel":
            crea.append(op.name)
        elif nombre == "DeleteModel":
            borra.append(op.name)
        elif nombre == "AddField":
            agrega.append(f"{op.model_name}.{op.name}")
        elif nombre == "RemoveField":
            quita.append(f"{op.model_name}.{op.name}")
        elif nombre == "AlterField":
            cambia.append(f"{op.model_name}.{op.name}")
        elif nombre == "RenameField":
            renombra.append(f"{op.model_name}.{op.old_name}→{op.new_name}")
        elif nombre == "AddConstraint":
            restr_mas.append(f"{op.model_name}.{op.constraint.name}")
        elif nombre == "RemoveConstraint":
            restr_menos.append(f"{op.model_name}.{op.name}")
        elif nombre == "AddIndex":
            idx_mas.append(f"{op.model_name}.{op.index.name}")
        elif nombre == "RemoveIndex":
            idx_menos.append(f"{op.model_name}.{op.name}")
        elif nombre in ("AlterModelOptions", "AlterModelManagers", "AlterUniqueTogether", "AlterIndexTogether"):
            ajustes.append(op.name)
        elif nombre == "RunPython":
            codigo = getattr(op.code, "__name__", "?")
            detalle = primera_frase(getattr(op.code, "__doc__", "")) or FUNCIONES_SIN_DOCSTRING.get(codigo, "")
            funciones.append(f"`{codigo}`" + (f": {detalle}" if detalle else ""))
        elif nombre == "RunSQL":
            funciones.append("SQL directo")
        else:
            funciones.append(f"`{nombre}`")
    partes = []
    for rotulo, lista in (("Crea", crea), ("Elimina modelos", borra), ("Agrega campos", agrega), ("Quita campos", quita),
                          ("Modifica campos", cambia), ("Renombra campos", renombra), ("Agrega restricciones", restr_mas),
                          ("Quita restricciones", restr_menos), ("Agrega índices", idx_mas), ("Quita índices", idx_menos),
                          ("Ajusta opciones de", ajustes)):
        if lista:
            partes.append(f"**{rotulo}:** {lista_corta(list(dict.fromkeys(lista)))}")
    if funciones:
        partes.append("**Ejecuta:** " + "; ".join(dict.fromkeys(funciones)))
    return ". ".join(partes) + "." if partes else "Sin cambios de esquema (fusión de ramas)."


def fecha_de_migracion(modulo):
    """Fecha de la cabecera «Generated by Django … on AAAA-MM-DD»; si la migración se escribió a mano, la fecha en que se
    agregó al repositorio (solo si hay historial git completo)."""
    ruta = Path(modulo.__file__)
    encontrada = re.search(r"on (\d{4}-\d{2}-\d{2})", " ".join(ruta.read_text(encoding="utf-8").splitlines()[:3]))
    if encontrada:
        return encontrada.group(1)
    try:
        corto = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ruta.parent, capture_output=True, text=True, timeout=20)
        if corto.returncode != 0 or corto.stdout.strip() != "false":
            return "—"
        log = subprocess.run(["git", "log", "--diff-filter=A", "--format=%as", "--", ruta.name], cwd=ruta.parent,
                             capture_output=True, text=True, timeout=20)
        fechas = log.stdout.split()
        return fechas[-1] if fechas else "—"
    except (OSError, subprocess.SubprocessError):
        return "—"


def escribir_migraciones(ruta, fecha):
    from django.db.migrations.loader import MigrationLoader
    cargador = MigrationLoader(None, ignore_no_migrations=True)
    hoja = cargador.graph.leaf_nodes("core")[0]
    plan = [n for n in cargador.graph.forwards_plan(hoja) if n[0] == "core"]
    L = ["# Historial de migraciones — aplicación `core`", "",
         f"Documento generado el {fecha} a partir de los archivos de `core/migrations/`. Cada migración es un cambio versionado del "
         "esquema: aplicadas en este orden sobre una base vacía dejan exactamente las tablas del [diccionario de datos](Diccionario_de_Datos.md).", "",
         f"Son {len(plan)} migraciones, en el orden en que se aplican (el que fijan sus dependencias). Hay dos numeradas 0018; "
         "la 0020 las une (migración de fusión).", "",
         "**Fecha:** día en que se creó la migración (cabecera de Django) o, si se escribió a mano, el día en que se agregó al repositorio; "
         "«—» si no se puede saber.", "",
         "| N.º | Migración | Fecha | Qué hace |", "|---|---|---|---|"]
    for orden, (app, nombre) in enumerate(plan, 1):
        modulo = importlib.import_module(f"core.migrations.{nombre}")
        resumen = resumir_migracion(cargador.disk_migrations[(app, nombre)])
        L.append(f"| {orden} | `{nombre}` | {fecha_de_migracion(modulo)} | {esc(resumen)} |")
    L.append("")
    Path(ruta).write_text("\n".join(L), encoding="utf-8")
    return len(plan)


# --------------------------------------------------------------------------------------------------
# Diagrama entidad-relación (Graphviz)
# --------------------------------------------------------------------------------------------------
def dot_er(esquema, info, compacto):
    doms = dominios_efectivos(esquema["tablas"])
    en_diagrama = [t for nombre, _, ts in doms if nombre != "Tablas internas de Django" for t in ts if t in info]
    color_de = {t: c for _, c, ts in doms for t in ts}
    leyenda = "    ".join(f'<FONT COLOR="{c}">■</FONT> {html.escape(n)}' for n, c, _ in doms if n != "Tablas internas de Django")
    L = ['digraph ER {',
         '  graph [rankdir=LR, fontname="Helvetica", fontsize=26, labelloc=t, pad=0.4, nodesep=0.45, ranksep=1.3, splines=true, newrank=true,'
         ' label=<<B>AgroAsesor — Modelo entidad-relación</B><BR/><FONT POINT-SIZE="15">'
         + ("Vista general: claves y primeras columnas de cada tabla" if compacto else "Vista completa: todas las columnas de cada tabla")
         + '</FONT><BR/><FONT POINT-SIZE="12" COLOR="#5b6773">PK clave primaria · FK clave foránea · UQ valor único · ? admite NULL · '
         'patas de gallo = muchos · barra = uno · círculo = opcional</FONT><BR/><FONT POINT-SIZE="13">' + leyenda + '</FONT>>];',
         '  node [shape=plain, fontname="Helvetica", fontsize=12];',
         '  edge [color="#5b6773", arrowsize=1.0, penwidth=1.3, dir=both];']
    for n, (dominio, _, tablas) in enumerate(doms):
        tablas = [t for t in tablas if t in en_diagrama]
        if not tablas:
            continue
        for t in tablas:
            d = info[t]
            claves_fk = list(d["fks"])
            if compacto:
                otras = [c for c in d["orden"] if c not in d["pk"] and c not in claves_fk][:3]
                visibles = d["pk"] + claves_fk + otras
                ocultas = len(d["orden"]) - len(visibles)
            else:
                visibles = d["pk"] + claves_fk + [c for c in d["orden"] if c not in d["pk"] and c not in claves_fk]
                ocultas = 0
            filas = [f'<TR><TD COLSPAN="3" BGCOLOR="{color_de[t]}" ALIGN="LEFT"><FONT COLOR="white" POINT-SIZE="14"><B> {t} </B></FONT></TD></TR>']
            for c in visibles:
                marca = "PK" if c in d["pk"] else ("FK" if c in d["fks"] else ("UQ" if c in d["unicas"] else ""))
                negrita = c in d["pk"]
                nombre = html.escape(c) + ("" if d["cols"][c]["nulo"] is False else " ?")
                nombre = f"<B>{nombre}</B>" if negrita else nombre
                tipo = html.escape(tipo_corto(d["cols"][c]["tipo"]))
                # puertos en los bordes de la tabla: «_w» (izquierda, columna referenciada) y «_e» (derecha, clave foránea)
                filas.append(f'<TR><TD ALIGN="LEFT" PORT="{html.escape(c)}_w">' + (f'<FONT POINT-SIZE="10" COLOR="#5b6773">{marca}</FONT>' if marca else '') + '</TD>'
                             f'<TD ALIGN="LEFT">{nombre}</TD>'
                             f'<TD ALIGN="LEFT" PORT="{html.escape(c)}_e"><FONT POINT-SIZE="10" COLOR="#5b6773">{tipo}</FONT></TD></TR>')
            if ocultas > 0:
                filas.append(f'<TR><TD COLSPAN="3" ALIGN="LEFT"><FONT POINT-SIZE="10" COLOR="#5b6773"><I>… y {ocultas} columnas más</I></FONT></TD></TR>')
            L.append(f'    "{t}" [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#8a96a3" BGCOLOR="white">'
                     + "".join(filas) + '</TABLE>>];')
    for fk in esquema["fks"]:
        if fk["origen"] not in en_diagrama or fk["destino"] not in en_diagrama:
            continue
        # origen (muchos o uno) -> destino (uno, obligatorio u opcional)
        cola = "teeodot" if fk["unica"] else "crow"
        cabeza = "teetee" if fk["obligatoria"] else "teeodot"
        L.append(f'  "{fk["origen"]}":"{fk["columna"]}_e":e -> "{fk["destino"]}":"{fk["col_destino"]}_w":w [arrowtail={cola}, arrowhead={cabeza}];')
    L.append('}')
    return "\n".join(L)


def dibujar(salida, esquema, info, formatos_completo=("png", "svg", "pdf")):
    if shutil.which("dot") is None:
        sys.exit("No se encontró Graphviz (`dot`): instálalo para generar los diagramas.")
    for compacto, base, formatos in ((True, "Modelo_Entidad_Relacion", ("png", "svg")),
                                     (False, "Modelo_Entidad_Relacion_completo", formatos_completo)):
        fuente = dot_er(esquema, info, compacto)
        for formato in formatos:
            destino = Path(salida) / f"{base}.{formato}"
            args = ["dot", f"-T{formato}"] + (["-Gdpi=110" if compacto else "-Gdpi=80"] if formato == "png" else [])
            resultado = subprocess.run(args, input=fuente.encode("utf-8"), capture_output=True)
            if resultado.returncode != 0:
                sys.exit(f"Graphviz falló: {resultado.stderr.decode()[:400]}")
            destino.write_bytes(resultado.stdout)


# --------------------------------------------------------------------------------------------------
# Esquema SQL (pg_dump)
# --------------------------------------------------------------------------------------------------
def volcar_sql(ruta, conexion, version_pg, fecha, n_migraciones, ultima):
    if shutil.which("pg_dump") is None:
        sys.exit("No se encontró `pg_dump`: instala las herramientas cliente de PostgreSQL.")
    d = conexion.settings_dict
    comando = ["pg_dump", "--schema-only", "--schema=public", "--no-owner", "--no-privileges", "--no-comments",
               "--no-tablespaces", "--no-security-labels", "-d", d["NAME"]]
    for opcion, clave in (("-h", "HOST"), ("-p", "PORT"), ("-U", "USER")):
        if d.get(clave):
            comando += [opcion, str(d[clave])]
    entorno = dict(os.environ)
    if d.get("PASSWORD"):
        entorno["PGPASSWORD"] = d["PASSWORD"]
    resultado = subprocess.run(comando, capture_output=True, env=entorno)
    if resultado.returncode != 0:
        sys.exit(f"pg_dump falló: {resultado.stderr.decode()[:400]}")
    lineas = []
    for linea in resultado.stdout.decode("utf-8").splitlines():
        if (linea.startswith(("SET ", "\\restrict", "\\unrestrict", "-- Dumped", "-- PostgreSQL database dump"))
                or linea.startswith("SELECT pg_catalog.set_config")):
            continue
        lineas.append(linea)
    cuerpo = "\n".join(lineas)
    cuerpo = re.sub(r"\A(?:--\n)+\n*", "", cuerpo)  # comentarios vacíos que deja el encabezado de pg_dump
    cuerpo = cuerpo.replace("CREATE SCHEMA public;", "CREATE SCHEMA IF NOT EXISTS public;")
    cuerpo = re.sub(r"\n{3,}", "\n\n", cuerpo).strip()
    cabecera = [
        "-- AgroAsesor — esquema de la base de datos (PostgreSQL)",
        f"-- Generado el {fecha} con `pg_dump --schema-only` sobre un {version_pg} vacío al que se aplicaron las",
        f"-- {n_migraciones} migraciones de `core` (hasta la {ultima[:4]}) y las de Django. Solo estructura: sin datos, roles ni permisos.",
        "-- La producción (Supabase) usa PostgreSQL 17; el esquema es el mismo.", "",
    ]
    Path(ruta).write_text("\n".join(cabecera) + "\n" + cuerpo + "\n", encoding="utf-8")


# --------------------------------------------------------------------------------------------------
def main():
    analizador = argparse.ArgumentParser(description="Genera las evidencias de la base de datos de AgroAsesor.")
    analizador.add_argument("--salida", default=str(Path(__file__).resolve().parent.parent), help="Carpeta donde se escriben los archivos.")
    analizador.add_argument("--fecha", default=datetime.date.today().isoformat(), help="Fecha que se anota en los documentos (AAAA-MM-DD).")
    analizador.add_argument("--sin-ssl", action="store_true", help="Quita sslmode=require de la conexión (para un PostgreSQL local sin SSL).")
    analizador.add_argument("--migrar", action="store_true", help="Aplica las migraciones antes de leer el esquema. Solo se permite sobre una base VACÍA.")
    args = analizador.parse_args()

    import django
    django.setup()
    from django.conf import settings
    from django.db import connection
    if args.sin_ssl:
        settings.DATABASES["default"].get("OPTIONS", {}).pop("sslmode", None)
    if connection.vendor != "postgresql":
        sys.exit("La base configurada no es PostgreSQL: define DATABASE_URL con una base PostgreSQL temporal ya migrada.")

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    glosario_tablas, glosario_cols = leer_glosario(GLOSARIO)
    if args.migrar:
        with connection.cursor() as cur:
            if consultar(cur, "select count(*) from pg_class where relnamespace = 'public'::regnamespace and relkind = 'r'")[0][0]:
                sys.exit("--migrar solo se permite sobre una base vacía, y esta ya tiene tablas. Crea una base temporal nueva.")
        from django.core.management import call_command
        call_command("migrate", interactive=False, verbosity=0)
    with connection.cursor() as cur:
        version_pg = "PostgreSQL " + consultar(cur, "show server_version")[0][0].split(" ")[0]
        n_migraciones, ultima = consultar(cur, "select count(*), max(name) from django_migrations where app = 'core'")[0]
        esquema = leer_esquema(cur)
    modelos = leer_modelos()
    info = armar(esquema, modelos, glosario_tablas, glosario_cols)

    # Comprobación: los modelos y la base tienen las mismas columnas.
    diferencias = []
    for tabla, d in info.items():
        if d["modelo"] is not None and set(d["campos"]) != set(d["cols"]):
            diferencias.append(tabla)
    print("Modelos y base coinciden en todas las tablas." if not diferencias else f"DIFERENCIAS en: {diferencias}")

    avisos = escribir_diccionario(salida / "Diccionario_de_Datos.md", esquema, info, glosario_tablas, glosario_cols, version_pg, args.fecha, n_migraciones, ultima)
    n_mig = escribir_migraciones(salida / "Historial_de_Migraciones.md", args.fecha)
    dibujar(salida, esquema, info)
    volcar_sql(salida / "Esquema_PostgreSQL.sql", connection, version_pg, args.fecha, n_migraciones, ultima)
    print(f"{version_pg} | tablas: {len(esquema['tablas'])} | columnas: {sum(len(c) for c in esquema['columnas'].values())} | "
          f"FK: {len(esquema['fks'])} | índices: {sum(len(i) for i in esquema['indices'].values())} | "
          f"CHECK: {sum(1 for r in esquema['restricciones'].values() for x in r if x['tipo'] == 'c')} | migraciones core: {n_mig}")
    print("Archivos en", salida)


if __name__ == "__main__":
    main()
