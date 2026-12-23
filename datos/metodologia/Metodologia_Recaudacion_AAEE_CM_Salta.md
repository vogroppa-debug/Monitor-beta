# Metodología — Recaudación AAEE (Convenio Multilateral) por letra de actividad · Salta

## Fuente
- Dirección General de Rentas de la Provincia de Salta — informes mensuales de recaudación en PDF.
- Portal: https://www.dgrsalta.gov.ar/Inicio/OtrasGestiones/Estadisticas
- Manifiesto (API): `GET https://api-test2.dgrsalta.gov.ar/contenidos-dinamicos-portales?filter={"where":{"descripcion":"estadisticas"}}`
- Descarga de cada PDF: `…/descargar-archivos/archivos/{archivo url-encoded}`.
- Fecha de extracción: 2026-12-23. Cobertura: 2021-01 a 2026-10 (70 meses).

## Alcance
- Impuesto a las Actividades Económicas, **régimen Convenio Multilateral**, por **letra de rama de actividad** (nomenclador CIIU rev.3, A–Q, más 'SIN CODIGO DE ACTIVIDAD').
- Se toma sólo la sección 'Recaudación por Actividad – Convenio Multilateral' (se descarta la sección Jurisdiccional A–U y la página de gráfico).
- El **período se toma del nombre de archivo** del informe. La tabla CD a veces está rotulada con el mes anterior (desfase de la fuente); los datos corresponden al mes del informe (verificado).

## Formato numérico (skill datasets)
- Montos en **configuración latina** (miles con punto, decimal con coma; p. ej. `26.407.439,55`).
- Se **unificaron a configuración inglesa** (decimal con punto, sin separador de miles) y se convirtieron a numérico. Unidad: **pesos argentinos (ARS) corrientes** (sin deflactar).
- Algunos PDF parten montos grandes en dos renglones; el parser los reensambla.

## Verificación de saltos de orden de magnitud
- La serie **crece ~15× entre 2021 y 2025 por inflación** (crecimiento monótono real, NO error).
- Se marca como sospechoso **sólo** un pico que **revierte** dentro de una misma letra (firma de un separador mal parseado).
- Picos sospechosos detectados: **2**.
  - letra L (idx 65): 6091955.77 → 114705.01 → 1485173.71
  - letra N (idx 25): 18571962.96 → 677.36 → 28052523.40
  - Nota: feb-2023 letra N = 677,36 es el **valor literal del PDF** de la fuente (anomalía de origen), no un error de parseo; se conserva.

## Incidencias
- 2021-12: la tabla CM del informe está rotulada 'ACTIVIDAD ene-22' (≠ mes del informe); se asignó al mes del informe.
- 2022-02: la tabla CM del informe está rotulada 'ACTIVIDAD ene-22' (≠ mes del informe); se asignó al mes del informe.
- 2024-09: la tabla CM del informe está rotulada 'ACTIVIDAD ago-24' (≠ mes del informe); se asignó al mes del informe.
- 2026-04: la tabla CM del informe está rotulada 'ACTIVIDAD mar-26' (≠ mes del informe); se asignó al mes del informe.

## Supuestos y limitaciones
- Fuente primaria provincial (declaración mensual de la DGR). Montos corrientes, sin deflactar.
- El nomenclador CIIU rev.3 del Convenio Multilateral difiere del esquema Jurisdiccional (A–U).
- Los nombres de archivo son irregulares; se resuelven leyendo el manifiesto de la API (no se hardcodean).
