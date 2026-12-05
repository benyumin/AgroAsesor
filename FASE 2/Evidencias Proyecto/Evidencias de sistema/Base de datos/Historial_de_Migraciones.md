# Historial de migraciones — aplicación `core`

Documento generado el 2026-12-04 a partir de los archivos de `core/migrations/`. Cada migración es un cambio versionado del esquema: aplicadas en este orden sobre una base vacía dejan exactamente las tablas del [diccionario de datos](Diccionario_de_Datos.md).

Son 29 migraciones, en el orden en que se aplican (el que fijan sus dependencias). Hay dos numeradas 0018; la 0020 las une (migración de fusión).

**Fecha:** día en que se creó la migración (cabecera de Django) o, si se escribió a mano, el día en que se agregó al repositorio; «—» si no se puede saber.

| N.º | Migración | Fecha | Qué hace |
|---|---|---|---|
| 1 | `0001_catalogo_calculadora` | 2026-09-28 | **Crea:** `Cultivo`, `TipoInsumo`, `Zona`, `Insumo`. |
| 2 | `0002_agricultor_predio_potrero_and_more` | 2026-10-02 | **Crea:** `Agricultor`, `Predio`, `Potrero`. **Agrega restricciones:** `predio.predio_superficie_positiva`, `potrero.potrero_superficie_positiva`. |
| 3 | `0003_cultivo_densidad_fuente_cultivo_densidad_url_and_more` | 2026-10-10 | **Agrega campos:** `cultivo.densidad_fuente`, `cultivo.densidad_url`, `cultivo.densidad_verificada`, `cultivo.rendimiento_fuente`, `cultivo.rendimiento_url`, `cultivo.rendimiento_verificado`, `insumo.advertencia_polinizadores` y 35 más. **Ejecuta:** `copy_plot_perimeters_to_geojson`: copia el perímetro de cada potrero al campo GeoJSON. |
| 4 | `0004_actividadagricola` | 2026-10-10 | **Crea:** `ActividadAgricola`. |
| 5 | `0005_predio_actualizado_predio_descripcion_and_more` | 2026-10-11 | **Crea:** `PredioHistorial`. **Agrega campos:** `predio.actualizado`, `predio.descripcion`, `predio.observaciones`. **Ejecuta:** `close_existing_polygon_rings`: cierra los anillos de los polígonos ya guardados. |
| 6 | `0006_prediohistorial_potrero` | 2026-10-11 | **Agrega campos:** `prediohistorial.potrero`. |
| 7 | `0007_aceptacionpoliticas` | 2026-10-11 | **Crea:** `AceptacionPoliticas`. |
| 8 | `0008_configuracionagronomica_referenciaagronomica` | 2026-10-11 | **Crea:** `ConfiguracionAgronomica`, `ReferenciaAgronomica`. |
| 9 | `0009_temporadacultivo` | 2026-10-11 | **Crea:** `TemporadaCultivo`. |
| 10 | `0010_calculoagricola` | 2026-10-11 | **Crea:** `CalculoAgricola`. |
| 11 | `0011_insumo_dosis_maxima_hectarea_and_more` | 2026-10-11 | **Crea:** `ProblemaAgricola`. **Agrega campos:** `insumo.dosis_maxima_hectarea`, `insumo.unidad_dosis_maxima`, `insumo.vigencia_desde`, `insumo.vigencia_hasta`, `referenciaagronomica.rendimiento_ton_ha`, `insumo.problemas`. |
| 12 | `0012_referencia_anio` | 2026-10-12 | **Agrega campos:** `referenciaagronomica.anio_referencia`. **Agrega restricciones:** `referenciaagronomica.uniq_agro_ref_crop_zone_variety`. **Quita restricciones:** `referenciaagronomica.uniq_agro_ref_crop_zone_variety`. |
| 13 | `0013_temporada_problema_ficha` | 2026-10-12 | **Agrega campos:** `insumo.modo_aplicacion`, `problemaagricola.fuente_nombre`, `problemaagricola.fuente_url`, `problemaagricola.sintomas`, `problemaagricola.tipo`, `temporadacultivo.temporada_agricola`. **Modifica campos:** `prediohistorial.accion`. |
| 14 | `0014_actividad_cuaderno_campo` | 2026-10-12 | **Agrega campos:** `actividadagricola.condiciones_clima`, `actividadagricola.dosis`, `actividadagricola.fecha_realizada`, `actividadagricola.insumo`, `actividadagricola.insumo_otro`, `actividadagricola.objetivo`, `actividadagricola.prioridad` y 4 más. |
| 15 | `0015_uso_insumo_cultivo` | 2026-10-17 | **Crea:** `UsoInsumoCultivo`. |
| 16 | `0016_agricultor_rut_opcional` | 2026-10-26 | **Modifica campos:** `agricultor.rut`. |
| 17 | `0017_cargacatalogo` | 2026-11-11 | **Crea:** `CargaCatalogo`. |
| 18 | `0018_archivado_y_eliminacion_protegida` | 2026-11-15 | **Agrega campos:** `potrero.archivado_en`, `predio.archivado_en`. **Modifica campos:** `actividadagricola.potrero`, `prediohistorial.accion`, `prediohistorial.potrero`, `prediohistorial.predio`. **Ajusta opciones de:** `potrero`, `predio`. |
| 19 | `0019_ayuda_oculta` | 2026-11-15 | **Crea:** `AyudaOculta`. |
| 20 | `0018_quita_tablas_sin_uso` | 2026-11-14 | **Elimina modelos:** `ConfiguracionAgronomica`, `UsoInsumoCultivo`. **Quita restricciones:** `usoinsumocultivo.uso_insumo_cultivo_problema_unico`. |
| 21 | `0020_merge_20261119` | 2026-11-21 | Sin cambios de esquema (fusión de ramas). |
| 22 | `0021_remove_agricultor_rut` | 2026-11-21 | **Quita campos:** `agricultor.rut`. |
| 23 | `0022_limpieza_base_de_datos` | 2026-11-21 | **Elimina modelos:** `AyudaOculta`, `CargaCatalogo`, `ProblemaAgricola`. **Quita campos:** `agricultor.nombre`, `insumo.problemas`, `prediohistorial.geometria_anterior`, `prediohistorial.geometria_nueva`. **Ejecuta:** `copiar_nombre_a_la_cuenta`: Si la cuenta no tiene nombre propio, le pasa el de su ficha antes de quitar core_agricultor.nombre. |
| 24 | `0023_reparar_referenciaagronomica` | 2026-11-22 | **Ejecuta:** `reparar_referencia_agronomica`: Reconstruye la tabla ReferenciaAgronomica si falta. |
| 25 | `0024_cache_compartida` | 2026-11-22 | **Crea:** `CacheCompartida`. **Ejecuta:** `cerrar_acceso_publico`: En Supabase, toda tabla nueva nace legible y escribible por la API pública (roles anon y authenticated). |
| 26 | `0025_lista_sag_organica` | 2026-11-24 | **Crea:** `RegistroListaSAG`. **Ejecuta:** `cerrar_acceso_publico`: Igual que en 0024: en Supabase la tabla nueva nace abierta a la API pública; se cierra (solo en PostgreSQL). |
| 27 | `0026_plaguicidas_y_variedades_sag` | 2026-11-26 | **Crea:** `RegistroPlaguicidaSAG`, `VariedadSAG`. **Ejecuta:** `cerrar_acceso_publico`: Igual que en 0024: en Supabase las tablas nuevas nacen abiertas a la API pública; se cierran (solo en PostgreSQL). |
| 28 | `0027_identidadgoogle_reclamogoogleantiguo` | 2026-11-27 | **Crea:** `EventoVinculoGoogle`, `IdentidadGoogle`, `ReclamoGoogleAntiguo`. |
| 29 | `0028_reconocer_cuentas_google_antiguas` | 2026-11-29 | **Ejecuta:** `crear_lista`: crea la lista cerrada de cuentas de Google antiguas. |
