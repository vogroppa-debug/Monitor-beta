# Construcción: permisos de edificación 2019-2020

El tablero «Construcción (permisos de edificación)» usa el relevamiento mensual del INDEC
(`Salta_permisos_construccion_INDEC_municipio_mensual.csv`), que empieza en enero de 2021 y cubre
5 municipios: Ciudad de Salta, San Ramón de la Nueva Orán, Tartagal, General Güemes y Metán.

Para que el índice sintético empiece en 2019 se suman 2019 y 2020 del portal de datos abiertos
de Salta (Dirección General de Estadísticas y Censo, con datos de los mismos municipios).

| Archivo en `datos/` | Dataset del portal | Uso |
|---|---|---|
| `Salta_permisos_edificacion_DGE_destino_anual_2014_2025.csv` | [permisos-edificacion-superficie-destino-salta-2014-2025](https://datospublicos.salta.gob.ar/dataset/permisos-edificacion-superficie-destino-salta-2014-2025) | Total provincial anual (suma de los 17 destinos de obra) |
| `Salta_permisos_construccion_DGE_ciudad_trimestral_2014_2025.csv` | [permisos-construccion-trimestral-ciudad-salta-2014-2025](https://datospublicos.salta.gob.ar/dataset/permisos-construccion-trimestral-ciudad-salta-2014-2025) | Ciudad de Salta trimestral (obras nuevas + ampliaciones) |

## Reglas

- Sólo se toman 2019 y 2020 (`CONSTR_DGE_ANIOS` en `adapters.py`). Desde 2021 manda el INDEC.
- El total provincial del portal es sólo anual: en 2019-2020 no hay trimestres ni meses del total.
- Orán, Tartagal, General Güemes y Metán no tienen dato por municipio esos años; en el gráfico
  apilado 2019-2020 muestra sólo la Ciudad de Salta, y en el índice departamental esos
  departamentos siguen con relleno (su primer dato, 2021).
- El total 2021 del portal no se usa: coincide casi con la Ciudad de Salta sola (245.811 m²
  contra 293.467 m² del INDEC), es decir, le faltan los otros municipios.

## Control

El build corta si en 2022 o 2024 la superficie del portal difiere más de 1 % de la del INDEC, en
el total provincial o en la Ciudad de Salta. Resultado al incorporarlo (22-12-2026):

| Año | Total portal | Total INDEC | Ciudad portal | Ciudad INDEC |
|---|---|---|---|---|
| 2022 | 275.358 | 275.369 | 232.228 | 232.228 |
| 2024 | 218.601 | 218.601 | 173.758 | 173.758 |

## Valores sumados

| Año | Total: permisos | Total: m² | Ciudad: permisos | Ciudad: m² |
|---|---|---|---|---|
| 2019 | 981 | 330.311 | 834 | 285.646 |
| 2020 | 634 | 229.038 | 522 | 200.733 |
