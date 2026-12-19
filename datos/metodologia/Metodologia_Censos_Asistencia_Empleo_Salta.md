# Metodología — Asistencia escolar y tasa de empleo según los censos 2010 y 2022

Tres indicadores priorizados del PDES 2030, por departamento, por las 8 regiones del PDES y
para el total provincial:

| Indicador | Tablero | Hoja de la fuente | Salta 2010 | Salta 2022 |
|---|---|---|---|---|
| Tasa de asistencia escolar, 3 a 17 años | `pdes-asistencia` | T1_07 | 85,8 % | 90,4 % |
| Tasa de asistencia escolar de la población indígena, 4 a 17 años | `pdes-asistencia` | T1_10 | 85,6 % | 88,6 % |
| Tasa de empleo, 18 a 64 años | `pdes-trabajo` | T1_11 | 64,1 % | 66,9 % |

## Fuente

`Series anuales indicadores.xlsx` (CESS, diciembre de 2026), copiado al repositorio como
`datos/Series_anuales_indicadores_Salta.xlsx`. Son procesamientos propios de los **microdatos de
los Censos Nacionales de Población, Hogares y Viviendas 2010 y 2022 (INDEC)**: 2010 con el
cuestionario ampliado (muestra) ponderado por el factor de expansión `exph`; 2022 con el censo
completo. Es el mismo procesamiento que alimenta el tablero `pdes-trabajo`: la desocupación de
la hoja T1_12 coincide exactamente con la publicada ahí (7,66 % y 7,91 %).

## Sólo los años censales

La planilla trae una columna por año entre 2010 y 2022, pero **2011 a 2021 son interpolación
lineal** entre los dos censos (celdas amarillas en la planilla; tipo «Interpolado (lineal)» en
`Base_larga_indicadores_Salta.csv`). No son datos observados. El sitio publica **sólo 2010 y
2022**, el dato censal. La variación de la tabla de la portada es la diferencia entre los dos
censos, en puntos porcentuales (frecuencia «Intercensal»).

## Definiciones

**Asistencia escolar de 3 a 17 años.** Personas de 3 a 17 años que asisten a un establecimiento
educativo, sobre la población de 3 a 17 años.
- 2010: «asiste actualmente» (P18) sobre la población de 3 a 17 años con respuesta.
- 2022: asiste (CONASI) sobre la población de 3 a 17 años en edad escolar (EDAD_EDU), sin ignorados.

**Asistencia escolar de la población indígena de 4 a 17 años.** El mismo cociente, restringido a
la población indígena de 4 a 17 años.
- 2010: personas indígenas del cuestionario ampliado (`marca_indi = 1`).
- 2022: personas que se reconocen indígenas o descendientes de pueblos originarios (P22 = 1),
  en viviendas particulares.

**Tasa de empleo de 18 a 64 años.** Ocupados de 18 a 64 años sobre la población de 18 a 64 años
con condición de actividad conocida.

## Regiones

Las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y
Yungas sólo Orán. Los valores regionales vienen calculados en la fuente (cocientes de sumas, no
promedios de departamentos).

## Cautelas

- **Error muestral en 2010.** El cuestionario ampliado es una muestra: en los departamentos chicos
  la estimación de 2010 es imprecisa y una parte del cambio entre censos puede ser ruido.
- **La pregunta indígena cambia entre censos**: en 2010 se identifica en el cuestionario ampliado;
  en 2022, por autorreconocimiento. Las poblaciones indígenas de los dos censos no son
  estrictamente comparables.
- **Pocos casos indígenas.** En La Candelaria, Rosario de la Frontera, Guachipas y La Caldera la
  tasa indígena es inestable (Rosario de la Frontera da 100 % en 2022).
- La definición del denominador de asistencia no es idéntica en los dos censos (respuesta
  válida en 2010; edad escolar sin ignorados en 2022).

## Resultados salientes

- La asistencia de 3 a 17 años subió en casi todos los departamentos; los mayores avances son
  Guachipas (+13,5 p.p.) y Chicoana (+8,8 p.p.); bajó en Iruya (−3,2 p.p.) y La Candelaria
  (−1,0 p.p.). Rivadavia sigue siendo el más bajo (80,2 % en 2022).
- La asistencia indígena de 4 a 17 años pasó de 85,6 % a 88,6 %; Rivadavia (80,0 %) y Anta
  (81,1 %) son los más bajos en 2022.
- La tasa de empleo de 18 a 64 subió 2,8 p.p.; los mayores aumentos son Santa Victoria
  (+17,5 p.p.) e Iruya (+14,5 p.p.), y la única caída relevante es Rivadavia (−2,4 p.p.), que
  tiene la tasa más baja (46,9 %).

## Archivo de datos auxiliar: problema de formato

`Base_larga_indicadores_Salta.csv` (la misma información en formato largo) **perdió el punto
decimal en muchos valores**: 85,7872 figura como «857,872» y 86,556 como «86,556», mientras que
90,4 figura bien. El sitio no usa ese CSV: lee la planilla `.xlsx`, donde los valores son números.
Conviene regenerar el CSV antes de usarlo para otra cosa.

## Verificaciones del lector (`adapters._pdes_leer_series`)

- Busca la fila de encabezado «Unidad | Región | 2010 … 2022» y toma sólo las columnas 2010 y 2022;
  si falta alguna, el build se corta.
- Cada hoja debe tener 32 territorios (23 departamentos, 8 regiones y Total Salta); un nombre de
  departamento o región desconocido corta el build.
