# Metodología — Préstamos al sector agropecuario en Salta (BCRA)

Serie trimestral del **saldo de préstamos** de las entidades financieras al sector agropecuario en
Salta, en tres grupos —**Agricultura**, **Ganadería** y **Silvicultura**—, en pesos y en moneda
extranjera, desde el 1.er trimestre de 2000; y el **peso del agro en el total de préstamos** de la
provincia. Archivo: `datos/BCRA_Prestamos_Agro_Salta_trimestral.csv`. Script:
`actualizar_bcra_prestamos_agro_salta.py` (ver `Actualizar_BCRA_Prestamos_Agro_Salta.md`).

Cubre el indicador priorizado del CESS «Préstamos al sector agropecuario».

## Resultado en una línea

A fin de 2025 el saldo de préstamos al agro de Salta era de **$296.130 millones** (agricultura
$232.383 M, ganadería $63.607 M, silvicultura $139 M), el **14,5% de los préstamos de la
provincia**. El 76% estaba en moneda extranjera. En pesos constantes, el promedio de 2025 más que
duplicó al de 2024, tras caer a la mitad entre 2020 y 2023. En el 1T 2026: $348.413 M, el 16,5%.

## 1. Fuente

Banco Central de la República Argentina, página «Consultas de series estadísticas en formato TXT»
(<https://www.bcra.gob.ar/consulta-de-series-estadisticas-en-formato-txt/>):

- `vol3_ser.txt` — «Préstamos por actividad y provincia»: `código;dd/mm/aaaa;valor`, saldos a fin
  de trimestre en **miles de pesos**, desde marzo de 2000 (en la descarga del 19/12/2026, hasta
  marzo de 2026).
- `Series_estadisticas.xlsx` — diccionario de todas las series (código, nombre, moneda, archivo).

Es el capítulo XVI del Boletín Estadístico («Préstamos por actividades para el total de
entidades»). Nota metodológica del BCRA:
<https://www.bcra.gob.ar/archivos/Pdfs/PublicacionesEstadisticas/metact.pdf>.

## 2. Cobertura y unidad de análisis

- **Saldo de préstamos en efectivo** del total de entidades financieras, a fin de trimestre.
- **Actividad** = la actividad económica principal de quien recibe el crédito (CIIU).
- **Provincia:** el BCRA **estima** los importes por actividad y provincia aplicando
  participaciones relativas a la información de préstamos clasificados por actividad (nota
  metodológica). No es la suma de cada préstamo otorgado en Salta.
- **Moneda extranjera:** el BCRA la publica **expresada en pesos**; su evolución combina el crédito
  y el tipo de cambio.
- **Total de actividades** (denominador de la participación): incluye personas físicas.

## 3. Códigos y grupos

En Salta las series en moneda nacional ocupan los códigos 18446–18562 y las de moneda extranjera
18563–18679 (mismo orden: código ME = código MN + 117). El pedido fue Agricultura 18448–18463,
Ganadería 18464–18476 y Silvicultura 18479. Esos rangos contienen **subtotales anidados**
(18448 es el total agropecuario; 18449 ya suma 18450–18463; 18464 ya suma 18465–18476), así que
sumar el rango contaría dos veces. Se usan los subtotales:

| Grupo | Código MN | Código ME | Serie del BCRA |
|---|---|---|---|
| Agricultura | 18449 | 18566 | Cultivos y servicios agrícolas (cultivos agrícolas 18450, cultivos industriales 18454, semillas 18462, servicios agrícolas 18463) |
| Ganadería | 18464 | 18581 | Cría de animales y servicios pecuarios (ganado 18465, servicios pecuarios 18475, granja 18476) |
| Silvicultura | 18479 | 18596 | Silvicultura, extracción de madera y servicios conexos |
| Agropecuario | — | — | Suma de los tres = 18448 − 18478 |
| Total de actividades | 18562 | 18679 | Total de actividades económicas |

Queda afuera «Caza, captura de animales vivos…» (18478; $3,3 millones en diciembre de 2025).

## 4. Esquema del CSV

| Columna | Contenido |
|---|---|
| `anio`, `trimestre`, `periodo` | Año, 1 a 4 y `AAAA-Tn` |
| `grupo` | Agricultura, Ganadería, Silvicultura, Agropecuario, Total de actividades |
| `moneda` | Pesos, Moneda extranjera, Total |
| `saldo_miles` | Saldo a fin de trimestre, miles de pesos corrientes |

UTF-8 con BOM. Versión del 19/12/2026: 105 trimestres × 15 filas = 1.575 filas, sin vacíos.

## 5. Transformaciones en el sitio

- **Pesos constantes:** cada trimestre se deflacta por el IPC NOA del **último mes del trimestre**
  (el saldo es un stock a esa fecha) y queda en pesos del último mes publicado del IPC, igual que
  préstamos y depósitos del tablero. El IPC NOA empieza en diciembre de 2016: la serie en
  constantes arranca en el 4T 2016.
- **Anual** = promedio de los cuatro trimestres (ya deflactados, en constantes); sólo años completos.
- **Participación** = Agropecuario / Total de actividades, ambas monedas; en el anual, cociente de
  los promedios del año.

## 6. Verificación

- El script verifica en el diccionario que cada código diga la actividad, «provincia de Salta» y
  la moneda esperadas, y que 18448 = 18449 + 18464 + 18477, 18449 = 18450 + 18454 + 18462 + 18463 y
  18464 = 18465 + 18475 + 18476 en todos los trimestres y ambas monedas: OK.
- Valores de control, diciembre de 2025 (miles de $): Agricultura MN 58.475.006, ME 173.908.473;
  Ganadería MN 13.572.565, ME 50.034.642; Silvicultura MN 139.454, ME 0; Total de actividades MN
  1.390.192.086, ME 647.346.168.

## 7. En el sitio

Tablero **Crédito y depósitos (BCRA)** (`tema/financiero.html`): «Préstamos al sector
agropecuario» (por grupo), «Crédito agropecuario en pesos y en moneda extranjera» (ambos con
corrientes/constantes y trimestral/anual) y «Peso del agro en el crédito de Salta» (trimestral/
anual). Métricas `agro_corr`, `agro_real` y `agro_pct` en `financiero()` (`adapters.py`).
**Tabla de indicadores**, eje Económico-productivo, subeje Inversión y financiamiento: «Préstamos
al sector agropecuario (pesos constantes)» y «Participación del agro en los préstamos de Salta»
(`EXTRA["financiero"]` en `indicadores.py`), que cubren el priorizado en `priorizados.py`.

## 8. Supuestos y limitaciones

- **Estimación provincial** (sección 2): sirve para la evolución y el peso relativo, no para
  identificar préstamos concretos.
- **Moneda extranjera en pesos:** los saltos de 2018–2019 y 2024–2025 del tramo en moneda
  extranjera reflejan también las devaluaciones.
- **Actividad principal:** una empresa con varias actividades cuenta entera en la principal.
- **Revisiones:** el BCRA puede revisar trimestres anteriores; conviene regenerar la serie completa.
