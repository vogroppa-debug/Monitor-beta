# Metodología — Índice compuesto de conectividad (ICC) de Salta

Tablero: «Índice compuesto de conectividad (ICC)» (`tema/conectividad-icc.html`).
Actualización: `Actualizar_ENACOM_ICC_Salta.md`.

## Qué mide

La **calidad de los accesos a internet fijo** de Salta: qué parte de los accesos tiene
velocidades altas y qué parte usa tecnologías de mejor calidad. Es un índice de 0 a 100 elaborado
por el CESS a partir de los datos abiertos de ENACOM. 100 significa que todos los accesos tienen
más de 30 Mbps y son de fibra óptica.

No mide la velocidad real (ENACOM informa la velocidad contratada de cada acceso) ni la cobertura:
un departamento con pocos accesos, pero todos de fibra, puede tener un índice alto. Tampoco
incluye internet móvil. La cantidad de accesos cada 100 hogares está en el tablero
«Conectividad: internet fijo (ENACOM)».

## Fórmula

**ICC = 0,5 × IV + 0,5 × IT**

**Subíndice de velocidad (IV)**: promedio de los pesos de cada acceso según su rango de velocidad,
× 100.

| Rango de velocidad | Peso |
|---|---|
| Hasta 512 kbps | 0 |
| Más de 512 kbps hasta 1 Mbps | 0 |
| Más de 1 hasta 6 Mbps | 0,25 |
| Más de 6 hasta 10 Mbps | 0,25 |
| Más de 10 hasta 20 Mbps | 0,60 |
| Más de 20 hasta 30 Mbps | 0,60 |
| Más de 30 Mbps | 1 |
| Otros (sin rango informado) | 0 |

**Subíndice de tecnología (IT)**: promedio de los pesos de cada acceso según su tecnología, × 100.

| Tecnología | Peso en la serie provincial | Peso por departamento |
|---|---|---|
| Fibra óptica | 1 | 1 |
| Cablemódem | 0,75 | 0,75 |
| Wireless | 0,45 | 0,45 |
| ADSL | 0,15 | 0,15 |
| Satelital | 0 (ENACOM lo incluye en «Otros») | **0,45** |
| Celular, wimax, dial up, otros | 0 | 0 |

En ambos subíndices el denominador es el total de accesos, de modo que los accesos con peso 0
cuentan y bajan el índice.

## Fuentes (ENACOM, datos abiertos de internet)

| Tabla | Uso |
|---|---|
| [Accesos por rango de velocidad, por provincia](https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-velocidad-rango-provincias.aspx) | IV de la serie provincial, trimestral desde 2014-T1 |
| [Accesos por tecnología, por provincia](https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-tecnologias-provincias.aspx) | IT de la serie provincial |
| [Accesos por velocidad, por localidad](https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-velocidad-localidades.aspx) | IV por departamento (último trimestre) |
| [Accesos por tecnología, por localidad](https://indicadores.enacom.gob.ar/DatosAbiertos/Internet/accesos-tecnologias-localidades.aspx) | IT por departamento (último trimestre) |

## Dos series que no se mezclan

1. **Serie provincial (2014-T1 en adelante).** Sale de las tablas por provincia. En ellas ENACOM no
   separa el satelital: lo suma a «Otros», que pesa 0. Es la serie comparable en el tiempo y la
   que muestran las tarjetas, el gráfico de evolución y la tabla de indicadores de la portada.
2. **Apertura por departamento (2026-T2 en adelante).** Sale de las tablas por localidad, que
   separan el satelital. Por decisión del CESS (22/12/2026) el satelital pesa 0,45, igual que el
   wireless, porque las conexiones satelitales actuales ofrecen velocidades comparables. Se
   calcula también el total provincial con esa ponderación, para que los departamentos se puedan
   comparar con su propio total. ENACOM publica por localidad sólo el último trimestre, así que
   esta serie se acumula en cada actualización.

En 2026-T2 las dos dan, para Salta:

| | IV | IT | ICC |
|---|---|---|---|
| Serie provincial (satelital 0) | 85,63 | 71,02 | 78,32 |
| Desde localidades (satelital 0,45) | 85,58 | 77,97 | 81,78 |

La diferencia en tecnología (78,0 contra 71,0) es sólo de ponderación: los accesos son los mismos.
Con el satelital en 0, las localidades reproducen exactamente el IT provincial (71,02), y la suma de
satelital, celular, dial up y otros de las localidades (57.384) es igual a «Otros» de la tabla
provincial. No es posible llevar el satelital a 0,45 hacia atrás en la serie provincial: antes de
2026-T2 no se sabe qué parte de «Otros» era satelital, y esa parte creció mucho en los últimos años.

## Asignación a departamentos

Las localidades se agrupan por el partido (departamento) que informa ENACOM. El código de
departamento se toma de los primeros cinco dígitos del código de localidad del INDEC (`LinkIndec`).
Las filas «Otros» de cada partido (accesos sin localidad, casi todos satelitales) traen código 0 y se
asignan al departamento por el nombre del partido. El partido «OTROS» (13 accesos en 2026-T2) queda
como «Departamento no identificado» (66000) y no se muestra en el ranking. La velocidad por
localidad viene en Mbps y se agrupa en los rangos de la tabla anterior (el límite superior entra en
el rango).

## Diferencias con los scripts originales del Drive

Los scripts `ICC EVO _ Economia Conocimiento PDES.py` y `ICC _ Economia Conocimiento PDES.py`
(Datasets/Economía/Economia del Conocimiento) definieron el índice. El script de actualización del
repositorio los reemplaza con estos cambios:

- **Serie provincial: sin cambios.** Reproduce `ICC_Salta_Serie_Tiempo.csv` exactamente en los 50
  trimestres (diferencia máxima 0,00).
- **Velocidad por localidad: corregida.** El script original esperaba códigos de rango («0» a «6»),
  pero ENACOM publica la velocidad de cada localidad en Mbps (0,51; 10; 100; 226,5…). Casi ningún
  valor coincidía con un código y los accesos quedaban con peso 0: el IV de Capital daba 2,2 en vez
  de 96,7. Ahora los Mbps se agrupan en los mismos rangos que la serie provincial, y el IV
  provincial calculado desde las localidades coincide con el de la serie (85,58 contra 85,63).
- **Accesos por localidad: corregidos.** Los totales de `ICC_Salta_Partidos.csv` no coincidían con
  ENACOM (la limpieza de separadores de miles alteraba algunos valores). Ahora los accesos se leen
  directamente de ENACOM y suman exactamente el total provincial (319.688 en 2026-T2).
- **Descarga directa** de las páginas de ENACOM, con controles que frenan la escritura si algo no
  cuadra (ver `Actualizar_ENACOM_ICC_Salta.md`).

## Incidencias de la fuente

- **2024-T3:** ENACOM publica para Salta los mismos accesos por rango de velocidad que en 2023-T4
  (todas las columnas idénticas), mientras la tabla de tecnología sí cambia. El IV baja de 62,7 a
  60,9 ese trimestre y vuelve a subir después. Se deja como lo publica la fuente.
- **2024-T4:** el IV salta de 60,9 a 78,4. Los accesos de 6 a 10 Mbps caen de unos 66.000 a 16.000 y
  los de más de 30 Mbps suben de 99.000 a 133.000, con un total menor: es un cambio en cómo se
  informan los rangos, no una mejora de un trimestre a otro.
- **2026-T1:** los accesos totales de Salta pasan de 231.391 a 311.480 por cambios en la fuente (la
  misma nota está en el tablero de conectividad). El IT baja de 73,5 a 69,9 porque el aumento se
  concentra en «Otros» (satelital) y cablemódem.

## Verificación (22/12/2026)

- Serie provincial igual a `ICC_Salta_Serie_Tiempo.csv` del Drive en los 50 trimestres.
- 2026-T2: accesos por localidad = total provincial (319.688) en velocidad y en tecnología; IV e IT
  desde localidades con satelital 0 iguales a la serie (±0,1); «Otros» provincial = satelital +
  celular + dial up + otros de las localidades.
- El tablero se construye sin errores y se revisó en escritorio y en celular.
