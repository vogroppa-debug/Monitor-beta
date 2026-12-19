# Metodología — Superficie de áreas naturales protegidas de Salta

Superficie de las áreas naturales protegidas de Salta —nacionales (APN), provinciales del Sistema
Provincial de Áreas Protegidas (SiPAP) y reservas privadas reconocidas por la provincia—, por área
y acumulada según el año de creación, desde 1948. Archivo: `datos/Areas_Protegidas_Salta.csv`.
Script: `actualizar_areas_protegidas_salta.py` (ver `Actualizar_Areas_Protegidas_Salta.md`).

Cubre el indicador priorizado del CESS «Superficie de áreas protegidas».

## Resultado en una línea

Salta tiene **1.818.270 ha protegidas, el 11,7% de su territorio**: 191.830 ha en 5 áreas
nacionales, 1.602.328 ha en 13 áreas provinciales y 24.112 ha en 7 reservas privadas. La Reserva
Natural de Uso Múltiple **Los Andes** (1.485.972 ha, creada en 1980) es el 82% del total. La última
área incorporada es de 2019.

## 1. Fuente

Portal de datos públicos de Salta, Ministerio de Producción y Minería:

- «Áreas Naturales Protegidas de Jurisdicción Nacional en Salta»
  (`areas-naturales-protegidas-nacion-salta`, archivo `01_areas_protegidas_nacion_salta.csv`).
  Fuente original: Administración de Parques Nacionales, Dirección Regional NOA.
- «Áreas Naturales Protegidas de Jurisdicción Provincial en Salta»
  (`areas-naturales-protegidas-provincia-salta`, archivo `02_areas_protegidas_provincia_salta.csv`).
  Fuente original: Sistema Provincial de Áreas Protegidas (SiPAP).

El script pide la URL vigente de cada CSV a la API del portal (`package_show`).

## 2. El problema del CSV provincial

Los datasets no muestran la superficie a simple vista porque **en el CSV provincial los valores
están corridos una columna**: `superficie_aprox_has` está vacía, la superficie aparece en
`instrumento_legal` y el año de creación en `tenencia_tierra` (y la tenencia en
`plan_gestion_manejo`). El script toma la superficie del primer valor numérico entre
`superficie_aprox_has` e `instrumento_legal`, y el año del primer año de cuatro cifras entre
`anio_creacion` y `tenencia_tierra`. Si el portal corrige el archivo, sigue funcionando y lo avisa.

Formatos de número: «4.813» (Las Cañadas) se lee como 4.813 ha (punto de miles); «121,2» y
«33,17», con coma decimal; «17338.5», con punto decimal.

## 3. Qué se suma y qué no

**Se suman 25 áreas** con superficie: las 5 nacionales, 13 provinciales y 7 privadas (Campo
Alegre, Garrapatas, Río Juramento, Carabajal, Fincas Isla de los Novillos y Astilleros y Finca
Trementinal, Finca La Banda y Finca La Huella).

**Quedan fuera (8):**

| Área | Motivo |
|---|---|
| Reserva de Biosfera de las Yungas (sector Salta), 941.103 ha | Reconocimiento internacional (UNESCO) que se superpone con Baritú, El Nogalar y Laguna de Pintascayo, entre otras: sumarla contaría dos veces |
| Patrimonio de la Humanidad Qhapaq Ñan | Reconocimiento internacional, sin superficie |
| Abra de Acay, Angastaco, Quebrada de Cafayate | Monumentos naturales / reserva «sin delimitación legal» |
| Yaguareté, Tapir, Guacamayo verde | Monumentos naturales que protegen especies, no superficies |

**Jurisdicción:** Nacional (CSV de Nación), Privada (tenencia «Privada» en el CSV provincial) y
Provincial (el resto del SiPAP).

## 4. Esquema del CSV

| Columna | Contenido |
|---|---|
| `nombre_area` | Nombre de la fuente |
| `jurisdiccion` | Nacional, Provincial, Privada |
| `categoria` | Parque Nacional, Reserva de Uso Múltiple, Refugio de Vida Silvestre… |
| `departamento` | Departamento(s) |
| `anio_creacion` | Año de creación |
| `superficie_ha` | Superficie aproximada de declaración, en hectáreas |
| `incluida` | sí / no |
| `motivo_exclusion` | Por qué no se suma (vacío si se suma) |
| `fuente` | Fuente original que cita el portal |

## 5. En el sitio

- **Serie anual**: el año N suma las áreas creadas hasta N con su superficie actual, desde 1948
  (Parque Nacional El Rey) hasta el año en curso, por jurisdicción y total.
- **Porcentaje del territorio**: superficie protegida sobre **155.488 km²** (15.548.800 ha),
  superficie de la provincia según el IGN.
- Tablero **Áreas naturales protegidas** (`tema/areas-protegidas.html`, eje Territorio, ambiente y
  turismo → Ambiente): superficie acumulada por jurisdicción, porcentaje del territorio y
  superficie de cada área. Lo arma `areas_protegidas()` en `adapters.py`.
- **Tabla de indicadores**: «Superficie de áreas protegidas» (ha) y «Áreas protegidas (% del
  territorio provincial)»; la primera cubre el priorizado en `priorizados.py`.

## 6. Verificación

- Nacionales: 72.439 + 64.117 + 7.837 + 3.275 + 44.162 = 191.830 ha.
- Provinciales con superficie: 21 áreas, 1.626.439,87 ha (públicas 1.602.327,5 + privadas
  24.112,37).
- Total 1.818.269,87 ha = 11,69% de 15.548.800 ha.

## 7. Supuestos y limitaciones

- **Superficie de declaración**, aproximada; no es una medición cartográfica ni descuenta
  superposiciones que la fuente no informa. Posibles superposiciones sin verificar: Trasfondo del
  Trementinal (provincial) y Fincas Isla de los Novillos y Trementinal (privada); Valle de Acambuco
  y Lotes anexos de Acambuco.
- **Historia reconstruida**: la serie usa el año de creación y la superficie actual; no registra
  ampliaciones, recategorizaciones ni desafectaciones.
- **Categorías de protección distintas**: suma parques (protección estricta) con reservas de uso
  múltiple (Los Andes) y reservas privadas. Por eso el tablero muestra también cada área por
  separado.
- **Actualización**: la serie cambia sólo cuando se crea un área o el portal corrige superficies;
  el dato del año en curso repite el del año anterior si no hubo cambios.
