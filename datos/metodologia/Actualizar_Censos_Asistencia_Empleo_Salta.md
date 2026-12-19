# Actualización — Asistencia escolar y tasa de empleo (censos)

Los tres indicadores (asistencia escolar de 3 a 17 años, asistencia de la población indígena de
4 a 17 años y tasa de empleo de 18 a 64 años) salen de los censos 2010 y 2022. No hay descarga
automática: son procesamientos propios de microdatos y cambian sólo con un censo nuevo o una
corrección del procesamiento.

Metodología y cautelas: `Metodologia_Censos_Asistencia_Empleo_Salta.md`.

## Pasos

1. Guardar la versión nueva de `Series anuales indicadores.xlsx` en `datos/` del repositorio con el
   nombre **`Series_anuales_indicadores_Salta.xlsx`**.
2. Mantener la estructura de las hojas **T1_07** (asistencia 3–17), **T1_10** (asistencia indígena
   4–17) y **T1_11** (empleo 18–64): una fila de encabezado que empieza con «Unidad», la segunda
   columna con la región (o «Región» / «Provincia» para las filas de región y total) y una columna
   por año.
3. Correr `python build.py`.

## Con un censo nuevo (2030)

Agregar el año a `PDES_ANIOS_CENSO` en `adapters.py` (hoy `(2010, 2022)`). El lector toma
**sólo** esos años: los intermedios interpolados de la planilla nunca se publican.

## Qué controla el build

- Que la hoja tenga las columnas de todos los años censales.
- Que haya 32 territorios por hoja (23 departamentos, 8 regiones del PDES y Total Salta).
- Que cada nombre de departamento o región sea conocido (las regiones «Valles de Lerma» y
  «Prepuna» se renombran a «Valle de Lerma» y «Pre-Puna», como en el informe del PDES).

Si algo de eso falla, el build se corta con un mensaje que dice la hoja y el problema.
