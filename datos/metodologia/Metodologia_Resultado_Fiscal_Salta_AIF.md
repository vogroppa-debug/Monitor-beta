# Metodología — Resultado fiscal mensual de Salta (Esquema Ahorro-Inversión-Financiamiento)

## Fuente
- Ministerio de Economía / Presupuesto de la Provincia de Salta — Esquema Ahorro-Inversión-
  Financiamiento (AIF), informes mensuales en PDF.
- Portal: https://presupuesto.salta.gob.ar/esquema-ahorro-inversion/ (archivos `EsquemaMMYY.pdf`).
- Fecha de extracción: 2026-12-23. Cobertura: 2021-01 a 2026-08 (67 meses).

## Variables (columna EJECUCIÓN / EJECUTADO, consolidada Adm. Central + Org. Descentralizados)
- **VI. Ingresos totales** (I + IV) y **VII. Gastos totales** (II + V) — contexto/validación.
- **VIII. Resultado financiero previo** (VI − VII) — el usuario lo denomina *resultado fiscal primario*. `res_fin_previo_viii_*`.
- **XI. Resultado financiero** (VIII + IX − X). `res_financiero_xi_*`.
- **Intereses y gastos de la deuda** (`intereses_deuda_*`): línea *Rentas de la Propiedad* **dentro de Gastos Corrientes** (no confundir con la homónima de Ingresos Corrientes, que es renta de la propiedad cobrada). Es la clasificación AIF de los intereses de la deuda.
- **Resultado primario calculado** (`res_primario_*`) = **XI + intereses de deuda** — cálculo propio (ver 'Resultado primario' más abajo).
- Cada variable se entrega **acumulada** (YTD, como se publica) y en **flujo mensual** (des-acumulado = acum[m] − acum[m−1]; enero = acum[enero]). Unidad: ARS corrientes.

## Formato numérico (skill datasets)
- Configuración **latina** → unificada a **inglesa** (decimal con punto). Negativos: con signo adelante en la plantilla mensual (`-1.234,00`) y **al final** en la de cierre (`1.234,00-`).
- Las plantillas nuevas agregan una columna **%**; la Ejecución/Ejecutado es el último número de la línea **que no está seguido de `%`**.

## Dos plantillas de PDF
- **Mensual acumulada** (la mayoría): 'EJECUCION ACUMULADA AL dd/mm/aaaa', columnas Adm. Central / Org. Descentralizados / Total (+ %). Se toma la columna **Total de Ejecución**.
- **Consolidada anual (informes de diciembre)**: 'Periodo Seleccionado / Hasta Mes: 12', única columna **EJECUTADO** ya consolidada; etiquetas con guion ('VIII - …').

## Hallazgos e incidencias
- **Reconciliación** VIII = VI − VII: máx |diferencia| = 0.01 (OK).
- **XI = VIII en todos los meses** (máx |dif| = 0.00): en la AIF de Salta las contribuciones figurativas (IX) igualan a los gastos figurativos (X), por lo que el Resultado Financiero coincide con el Resultado Financiero Previo. Se mantienen ambas columnas por pedido.
- **Informes de diciembre = cierre anual definitivo**: re-expresan el resultado del año (a la baja respecto de noviembre). Por eso el **flujo mensual de diciembre** incorpora ajustes de cierre y no representa sólo la actividad de diciembre. Ejemplos VIII acum (millones ARS):
  - 2021: nov 10,656 → dic 6,670.
  - 2022: nov 24,775 → dic 4,241.
  - 2023: nov 10,346 → dic 5,520.
  - 2025: nov 137,317 → dic 45,594.
- **Meses no publicados en la fuente**: 2024-12 (p. ej. no hay cierre anual 2024; el último dato 2024 es el acumulado a noviembre).
- La serie **acumulada** puede subir y bajar mes a mes (un mes deficitario reduce el acumulado): es normal en un resultado devengado, no es error de parseo. La escala crece por inflación.

## Supuestos y limitaciones
- Cifras de ejecución consolidadas (Adm. Central + Organismos Descentralizados), devengado, ARS corrientes (sin deflactar).
- 'Resultado financiero previo' (VIII) no es el *resultado primario* en sentido estricto (éste excluiría intereses de deuda); se respeta la denominación del pedido y la línea VIII de la fuente.

## Resultado primario (cálculo propio)
- **La fuente NO publica una línea de resultado primario.** El esquema AIF de Salta sólo presenta III. Resultado económico, VIII. Resultado financiero previo, XI. Resultado financiero y XIV. Resultado final; la palabra 'primario' no aparece en ninguno de los informes.
- El **resultado primario** (resultado financiero **antes de** intereses de deuda) se **calcula** aquí como `res_primario = XI (resultado financiero) + intereses de deuda`.
- Los **intereses de deuda** se toman de la línea *Rentas de la Propiedad* **de Gastos Corrientes** (la clasificación AIF imputa ahí los intereses y gastos de la deuda). Se distingue de la línea homónima de Ingresos Corrientes por su posición (posterior al encabezado 'GASTOS CORRIENTES').
- Intereses de deuda hallados en **67/67** meses; en todos son ≥ 0, por lo que el primario resulta siempre ≥ resultado financiero (coherente).
- Es un **cálculo propio**, no un dato publicado por la fuente; se documenta como tal.
