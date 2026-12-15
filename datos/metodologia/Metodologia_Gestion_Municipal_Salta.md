---
confidencial: true
---

# Metodología — Indicadores de gestión municipal, Provincia de Salta

Datasets:
`Gestion_Municipal_Salta_municipio_1985-2026.csv`,
`Gestion_Municipal_Salta_region_1985-2026.csv`,
`Gestion_Municipal_Salta_provincia_1985-2026.csv`,
`Gestion_Municipal_Salta_instrumentos.csv`.

Síntesis para lectura: `Síntesis de indicadores de gestión municipal.xlsx`.
Fecha de elaboración: 2026-12-15.
Runbook y script: `Actualizar_Gestion_Municipal_Salta.md`.

> **Leer antes de usar**
>
> 1. Las series cuentan **municipios**, no instrumentos, y son **acumuladas**: no hay que sumar años.
> 2. El índice de capacidades (D1.11) **no tiene serie**: solo hay medición 2026.
> 3. De los 22 PET, **13 no están verificados** con el documento. Para usar solo los verificados está la métrica `pet_verificado`. No sumar las dos: una incluye a la otra.
> 4. La hoja «Series temporales» de la matriz de origen usa otro criterio y **no coincide** con estos CSV (ver *Incidencias*).

## Fuente

Relevamiento propio del Monitor (área Territorio, Ambiente y Turismo). No hay una publicación oficial que reúna estos datos para los 60 municipios.

| Archivo de origen (carpeta `fuentes/`) | Contenido |
|---|---|
| `2026-12 Matriz de capacidades de gestión municipal (v08).xlsx` | Hojas usadas: «Base municipios» (60 municipios, Cartas Orgánicas, índice), «Instrumentos verificados» (43 instrumentos) y «Series temporales» (solo la columna del POT provincial) |
| `puente_municipios.csv` | Región de cada municipio, según dónde vive la mayoría de su población (radios del Censo 2022) |

La matriz se armó con el Boletín Oficial y el Digesto Jurídico de Salta, los documentos de los planes, la Biblioteca de Planes Locales de la DNPET y el estudio de ISUT-UCaSal (2022). La columna `nivel_fuente` del listado indica la calidad de cada dato:

| Nivel | Tipo de fuente |
|---|---|
| 1 | Documento del instrumento o norma publicada |
| 2 | Sitio oficial o fuente secundaria |
| 3 | Publicación académica |
| 4 | Prensa |

## Indicadores

| Código | `metrica` | Qué cuenta | Año que se toma |
|---|---|---|---|
| D1.6 | `pot_provincial_vigente` | Plan de Ordenamiento Territorial provincial: 0 = no hay, 1 = hay. Solo en el CSV provincial | Sanción |
| D1.7 | `plan_urbano_aprobado` | Municipios con PIDUA, PDUA, PEDUA o PUA aprobado por ordenanza | Aprobación |
| D1.8 | `codigo_vigente` | Municipios con código urbano, de ordenamiento o de edificación, u ordenanza de planeamiento, aprobado o vigente | Aprobación |
| D1.9 | `carta_organica_vigente` | Municipios con Carta Orgánica vigente. Cuenta la primera Carta; las reformas no suman | Sanción de la ley provincial |
| D1.10 | `pet_elaborado` | Municipios con Plan Estratégico Territorial elaborado, tenga o no ordenanza | Documento |
| D1.10 | `pet_verificado` | De los anteriores, los cotejados con el documento | Documento |
| D1.11 | `indice_capacidades` | Índice de 0 a 1. Solo 2026 | Relevamiento |

**Índice de capacidades.** Compara lo que el municipio tiene con lo que le corresponde por tamaño y rol territorial. Considera Carta Orgánica (solo si supera los 10.000 habitantes), código, plan (estratégico, operativo y metropolitano) y participación en instrumentos supramunicipales. Cada dimensión puntúa 0 (no tiene), 0,5 (elaborado sin aprobar) o 1 (aprobado), y el índice es el promedio de las que le corresponden. El valor regional y el provincial son promedios simples: cada municipio pesa igual. El detalle está en la hoja «Metodología» de la matriz.

## Cobertura

| Dataset | Universo | Filas | Clave única |
|---|---|---|---|
| Municipio | 60 municipios | 12.660 | `anio + municipio + metrica` |
| Región | 8 regiones del PDES 2030 | 1.688 | `anio + region_pdes + metrica` |
| Provincia | Total provincial | 253 | `anio + metrica` |
| Instrumentos | Instrumentos y Cartas, con su respaldo | 70 | — |

Años: 1985 a 2026. El universo es fijo: los 60 gobiernos locales del Censo 2022, aunque alguno se haya creado después de 1985.

## Esquema de los CSV

Separador `,`, decimal `.`, sin separador de miles, codificación `utf-8-sig`. En las tres series, la última columna es `valor` y la anterior, `metrica`.

| Columna | Descripción |
|---|---|
| `anio` | 1985–2026 |
| `cod_indec` | Código INDEC del municipio |
| `municipio`, `departamento` | Nombres según INDEC |
| `region_pdes` | Una de las 8 regiones |
| `n_municipios` | Municipios de la región o de la provincia. Sirve para calcular el porcentaje |
| `habilitado_carta`, `n_habilitados_carta` | En municipio, 1 si supera los 10.000 habitantes (Censo 2022) y puede dictar Carta Orgánica. En región y provincia, cuántos son. Es el denominador de D1.9 |
| `metrica` | Ver *Indicadores* |
| `valor` | En municipio: 0 o 1. En región y provincia: cantidad de municipios. En `indice_capacidades`: 0 a 1 |

El CSV regional **no incluye fila provincial**, para que los gráficos no cuenten dos veces el total.

`Gestion_Municipal_Salta_instrumentos.csv`: `tipo`, `nivel`, `municipio` (o ámbito), `anio_documento`, `anio_aprobacion`, `norma`, `estado`, `elaboracion`, `fuente`, `nivel_fuente`. Incluye planes sin aprobar, la Carta pendiente de publicación e instrumentos de alcance mayor al municipal: ninguno de ellos entra en las series D1.7 a D1.9.

## Resultados provinciales

| Métrica | Años en que cambia (acumulado) |
|---|---|
| `pot_provincial_vigente` | 0 en todo el período |
| `plan_urbano_aprobado` | 2003: 1 · 2015: 2 |
| `codigo_vigente` | 2008: 1 · 2009: 2 · 2019: 3 · 2025: 5 |
| `carta_organica_vigente` | 1988: 1 · 1989: 7 · 1990: 8 · 1993: 9 · 1995: 11 · 1997: 12 · 2008: 15 · 2016: 16 · 2018: 20 · 2026: 26 |
| `pet_elaborado` / `pet_verificado` | 2018: 22 / 9 |
| `indice_capacidades` | 2026: 0,24 |

## Verificación

El script se detiene si falla alguno de estos controles:

- 60 municipios, todos con región.
- Todo municipio del listado de instrumentos existe en la hoja base.
- Sin claves duplicadas.
- La suma de municipios coincide con la de regiones y con el total provincial, en todos los años.
- Ninguna serie acumulada baja.

Además, el 2026-12-15 se compararon los valores regionales con los del anexo de indicadores regionalizados (D1.7 a D1.11): coinciden en todos los años.

## Incidencias

- **Cartas Orgánicas: 26.** Coincide con la lista oficial del Boletín Oficial, consultada el 2026-12-15 (<https://boletinoficialsalta.gob.ar/Cartas_Organicas.php>): 20 hasta 2018 y 6 de 2026. El informe de capacidades y la matriz de indicadores TAT de octubre decían 25, cifra que no coincidía con su propia lista de municipios (23).
- **Altas de 2026.** Campo Quijano (Ley 8.544), El Carril (8.545), Las Lajitas (8.547), Chicoana (8.556), El Galpón (8.558) y Apolinario Saravia (8.563). Las tres que faltaban en el relevamiento de octubre son Las Lajitas, El Galpón y Apolinario Saravia.
- **Rivadavia Banda Norte.** Carta sancionada el 2026-11-26 (Expte. 91-54.220/2026), pendiente de publicación. No se cuenta. Al publicarse, D1.9 pasa a 27 y el índice del municipio, de 0,125 a 0,25.
- **Sin Carta publicada.** El Quebrachal y Rivadavia Banda Sur, los otros dos municipios habilitados.
- **Santa Victoria Este.** Ley 8.123, sancionada el 2018-11-15.
- **Rosario de la Frontera.** Ley 6.572, sancionada el 1989-11-23 y publicada el 1990-01-05. Se registra 1989, porque la serie usa el año de sanción.
- **San Ramón de la Nueva Orán.** Se toma la Carta de 1989 (Ley 6.571). La Ley 8.541 de 2026 aprobó una nueva, que no suma.
- **General Güemes, código de 2008.** Figura vigente en ISUT-UCaSal (2022), sin ordenanza localizada. Se cuenta en D1.8, pero no en el índice.
- **Salta.** El PIDUA II es un documento de 2015 aprobado en 2019. No altera D1.7, porque el municipio ya entra en 2003. Los números de las ordenanzas 12.107/2003, 13.810/2009, 15.672/2019 y 16.486/2025 vienen de fuentes secundarias.
- **PET sin verificar (13).** Cachi, Embarcación, General Ballivián, General Pizarro, La Poma, La Viña, Molinos, Payogasta, Salta, San Antonio de los Cobres, Tartagal, Tolar Grande y Vaqueros. Figuran por título en la biblioteca de la DNPET, que no informa año ni autor. El año 2018 sale del relevamiento de octubre.
- **Tartagal.** ISUT-UCaSal registra solo un Plan de Desarrollo Local de 2015.
- **La Caldera.** ISUT-UCaSal le atribuye un PET 2018 que no está en la biblioteca de la DNPET. No se cuenta.
- **Hoja «Series temporales» de la matriz.** En planes llega a 9 porque incluye los no aprobados. En códigos cuenta instrumentos: dos de Salta y ninguno de General Güemes. En PET incluye solo los 9 verificados.

## Supuestos y limitaciones

- Una vez que un municipio tiene el instrumento, se supone que lo conserva. No se relevaron derogaciones.
- El 0 significa «sin instrumento registrado en el relevamiento», no ausencia comprobada.
- D1.9 tiene un techo legal: solo pueden dictar Carta Orgánica los municipios de más de 10.000 habitantes, que son 29 de 60. Para calcular porcentajes se usa `n_habilitados_carta` (26 de 29, 90 %), no `n_municipios`. La habilitación del Censo 2022 se aplica a toda la serie.
- Las regiones son las del PDES 2030. Si cambia la zonificación, se reemplaza `puente_municipios.csv` y se vuelve a correr.

## Pendientes

1. Confirmar si los PDUA 2015 de Cerrillos y La Merced fueron aprobados. De ser así, D1.7 pasa de 2 a 4.
2. Localizar la ordenanza del código de General Güemes.
3. Cotejar con el texto las cuatro ordenanzas de Salta.
4. Verificar los 13 PET con el documento, empezando por Tartagal.
5. Seguir la publicación de la Carta de Rivadavia Banda Norte.
