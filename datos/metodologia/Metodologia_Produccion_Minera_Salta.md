# Metodología — Producción minera de Salta por sustancia (2016–2025)

Documenta `Produccion_Minera_Salta_sustancia_anual.csv`, que genera
`actualizar_produccion_minera_salta.py`. Los pasos para actualizarlo están en
`Actualizar_Produccion_Minera_Salta.md`.

## 1. Qué es este dataset

La **producción minera física** declarada en la provincia de Salta entre 2016 y 2025: 18
sustancias —13 minerales y 5 rocas de aplicación— con su volumen anual y su unidad de medida.
Es un panel completo de **180 filas** (18 × 10), de las cuales 121 tienen dato.

Es el único dato de producción minera con apertura por sustancia que se publica para Salta. El
Monitor no lo tenía: el tema `mineria` del sitio trae empleo registrado (OEDE) y recaudación
tributaria del sector a nivel **nacional**, que no es atribuible a la provincia.

## 2. Fuente

Portal de datos abiertos de la Provincia de Salta (`datospublicos.salta.gob.ar`, CKAN),
organismo **Ministerio de Producción y Minería**, licencia **CC-BY**. Los tres archivos los
produce la misma oficina: **Secretaría de Minería y Energía de la Provincia — Subprograma Canon
y Estadísticas Mineras**.

| archivo del portal | contenido | filas | separador |
|---|---|---|---|
| `03_produccion_minera_sustancias_salta_2016_2025.csv` | 13 sustancias × 10 años | 130 | `,` |
| `04_produccion_rocas_aplicacion_salta_2016_2025.csv` | 5 rocas × 10 años | 50 | `,` |
| `19_mineria_hidrocarburos_produccion.csv` | las mismas sustancias, sin las celdas vacías | 83 | `;` |

Fecha de obtención: **7 de diciembre de 2026**. Los recursos se resuelven por la API de CKAN
(`package_show`), no por URL fija, porque el portal cambia la ruta de descarga en cada
actualización. El script guarda una URL de respaldo por si la API no responde, y lo informa
como incidencia cuando la usa.

**El tercer archivo no aporta dato nuevo: aporta un control.** Repite las mismas cifras del
archivo de sustancias, sin las celdas vacías y con otro separador. Se baja para cotejar uno
contra otro en cada corrida.

Dos rarezas del portal, que se dejan dichas sin tocar nada:

- Ese archivo se titula «Producción Minera **e Hidrocarburos**» y no trae un solo hidrocarburo.
  Su descripción además menciona áridos y rocas de aplicación, que tampoco trae.
- Usa `;` con fin de línea CRLF, mientras los otros dos usan `,`. Mismo portal, mismo organismo,
  misma carga, formatos distintos.

## 3. Formato numérico detectado

La comprobación decisiva: si la fuente viniera en configuración latina y se leyera como inglesa,
`2027.22` pasaría a valer 2,02722 o fallaría, y la serie quedaría arruinada en silencio. El
script la decide **a nivel de columna**, no valor por valor, y la imprime en cada corrida.

| archivo | columna | configuración | criterio |
|---|---|---|---|
| `03_…sustancias` | `produccion` | **inglesa** | sólo puntos, con 1 y 2 decimales: no agrupan de a 3, así que el punto es decimal |
| `04_…rocas` | `produccion` | **inglesa** | sólo puntos, con 1 decimal |
| `19_…` | `volumen_produccion` | **inglesa** | sólo puntos, con 1 y 2 decimales |

Ninguna celda de las tres fuentes contiene una coma, así que la regla del último separador no
hace falta: no hay separador de miles que interpretar. La evidencia positiva de que el punto es
decimal son los valores que no agrupan de a tres dígitos: `2027.22`, `24.64`, `49.21`, `19.8`,
`28.27`, `2123.2`, `511.58`.

El script aborta la lectura de cualquier celda que traiga una coma y la reporta como incidencia,
en vez de adivinar.

## 4. Transformaciones aplicadas

Son pocas y ninguna toca los números:

1. **Unión de los dos archivos de producción** en una sola tabla larga, con una columna `grupo`
   que conserva de cuál vino cada fila.
2. **`.0` decorativo eliminado**: la fuente escribe `74607.0` para un entero; el CSV escribe
   `74607`. Los decimales genuinos se conservan (`2027.22`).
3. **Columna `clasificacion` agregada** (ver sección 7).
4. **Columna `fuente` del origen descartada**: es la misma cadena en las 180 filas
   («Secretaría de Minería y Energía - Subprograma Canon y Estadísticas»), así que vive acá en
   lugar de repetirse 180 veces.
5. **Las celdas vacías se conservan vacías.** No se imputan, no se interpolan y **no se pasan a
   cero**: en esta fuente, vacío significa «no declarado».

Esquema de salida:

```
anio,grupo,clasificacion,sustancia,unidad,produccion
```

Convenciones del repositorio: separador `,`, decimal `.`, sin separador de miles, UTF-8 con BOM,
fin de línea CRLF.

## 5. Verificaciones

El script corre seis controles y termina en `Sin incidencias.` o lista lo que encontró. Resultado
de la corrida del 7 de diciembre de 2026:

| verificación | resultado |
|---|---|
| Formato numérico por columna | inglesa en los tres archivos, 0 valores sin parsear |
| **Cotejo cruzado contra el tercer archivo del portal** | **83 celdas, 0 diferencias** |
| Panel completo | 18 × 10 = 180 filas, 0 faltantes, 0 repetidas |
| Unidad única por sustancia | 0 sustancias con unidad inconsistente |
| Saltos de orden de magnitud | 1, clasificado como dato real |
| Valores de control | **12 de 12** |

El cotejo cruzado es el control más fuerte que admite este dataset: el portal publica las mismas
cifras dos veces, en dos archivos distintos y en dos formatos distintos, y **coinciden
exactamente**. No es una verificación contra una fuente independiente —es el mismo organismo—,
pero descarta errores de transcripción y de lectura.

Valores de control fijos:

| control | valor |
|---|---|
| Filas · sustancias · años | 180 · 18 · 10 |
| Celdas con dato | 121 de 180 |
| Celdas cotejadas | 83 |
| Boratos 2025 | 96.087 tn |
| Áridos 2016 | 123.295 m³ |
| Arcilla 2023 | 581.775 tn |
| Doré oro y plata 2021 | 110.861 onzas |
| Diatomita, años con dato | 0 |

**Estos valores cambian cuando el portal publica un año nuevo.** Si cambian los años ya
publicados, el organismo revisó la serie, y eso hay que mirarlo antes de actualizar la lista
`CONTROLES` del script y las tablas de este documento.

## 6. Incidencias

Ninguna es un error de parseo ni se corrige. Todas son propiedades del dato que hay que conocer
antes de usarlo.

1. **59 de 180 celdas están vacías** (33 %). Vacío es «no declarado», nunca cero.

2. **La Diatomita no tiene un solo dato** en los diez años, pero figura en el catálogo del
   portal con su unidad. Se conserva en el dataset, vacía, porque la ausencia también es
   información: dice que la sustancia está contemplada y no se declara.

3. **El litio es discontinuo y cambia de forma mineral declarada.** Es la incidencia más
   importante del dataset:

   | sustancia | años con dato | qué pasa |
   |---|---|---|
   | Cloruro de Litio | 2016–2024, 9 de 10 | sin dato en 2025 |
   | Carbonato de Litio | 6 de 10 | 2.027,22 tn en 2022, 49,21 en 2023, 19,8 en 2024, 5.460 en 2025 |
   | Salmuera de Litio | sólo 2020–2022 | aparece y desaparece |
   | Hidróxido de Litio | sólo 2025 | aparece recién en el último año |

   El salto de 2025 del carbonato queda marcado por el detector de magnitud (148 veces la
   mediana de su propia serie). **No es un artefacto de parseo** —el formato numérico ya se
   verificó inglesa— sino un cambio en lo que las empresas declaran: cuando una planta pasa de
   declarar salmuera a declarar carbonato, o de cloruro a hidróxido, la serie de cada forma se
   corta aunque la actividad siga. **Leer una sola de estas cuatro filas como «la producción de
   litio de Salta» da un resultado equivocado.**

4. **Tres sustancias se cortan después de 2020-2021**: Yeso (último dato 2020), Caliza (2020) y
   Lajas (2020). No significa que la extracción se haya detenido: significa que dejó de
   declararse en esta serie.

5. **Oro y plata saltan de 10.935 a 110.861 onzas entre 2020 y 2021.** Ese salto sí es real: es
   la puesta en marcha del proyecto Lindero. Queda documentado para que no se lea como error.

## 7. Qué mide este dato, y qué no

**Es una declaración de canon minero, no un inventario de producción.** El Subprograma Canon y
Estadísticas Mineras registra lo que los titulares de derechos mineros declaran a efectos del
canon. De ahí vienen la mayoría de las rarezas de la sección anterior: las celdas vacías, las
sustancias que entran y salen, el cambio de forma mineral declarada.

Consecuencias prácticas:

- **Una celda vacía no autoriza a decir que no hubo producción.**
- **La serie de una sustancia no es la serie de una actividad**: si cambia la forma declarada,
  la actividad continúa aunque la fila se corte.
- **No hay apertura por departamento ni por yacimiento.** El portal publica sólo el total
  provincial.
- **No mide valor.** El valor exportado de los productos mineros está en el dataset hermano
  `Exportaciones_Mineras_Salta_rubro_anual.csv` (2019 al 1° trimestre de 2026, por grupo y rubro,
  en millones de US$ FOB), documentado en `Metodologia_Exportaciones_Mineras_Salta.md`. Su script
  cruza las dos series para publicar el precio implícito por onza del doré.
- **No mide ley ni calidad mineral**, sólo cantidades extraídas.

## 8. Las unidades: por qué no hay un total

Cinco unidades conviven en el mismo archivo:

| unidad | sustancias | qué es |
|---|---|---|
| `tn` | 12 | toneladas |
| `m3` | 3 | metros cúbicos (áridos, caliza, canto rodado) |
| `m2` | 1 | metros cuadrados (lajas) |
| `DMT` | 1 | *dry metric tonnes*, toneladas métricas secas (concentrado de cobre) |
| `Onzas` | 1 | onzas troy (doré de oro y plata) |

**Sumar entre sustancias no significa nada**, ni siquiera dentro de las rocas de aplicación,
donde conviven m³, toneladas y m². Cualquier agregado tiene que construirse dentro de una misma
unidad y decirlo.

El script verifica en cada corrida que **cada sustancia conserve una sola unidad en toda la
serie**, para que un cambio de unidad en el origen —que invalidaría la comparación temporal— no
pase inadvertido.

## 9. La columna `clasificacion`: una decisión propia

El portal ofrece un solo corte, que es de qué archivo viene cada fila. El dataset lo conserva
intacto en la columna **`grupo`** (`Sustancias minerales` / `Rocas de aplicación`).

La columna **`clasificacion`** es **un agrupamiento propio**, agregado para que el dataset se
pueda leer sin recorrer las 18 sustancias una por una:

| clasificación | sustancias | filas |
|---|---|---|
| Metalíferos | Concentrado de Cobre, Dore Oro y Plata | 20 |
| Litio | Carbonato, Cloruro, Hidróxido y Salmuera de Litio | 40 |
| No metalíferos | Boratos, Cloruro de Sodio, Diatomita, Ónix, Perlita, Puzolana, Yeso | 70 |
| Rocas de aplicación | Áridos, Caliza, Canto Rodado, Arcilla, Lajas | 50 |

El litio va aparte y no dentro de «no metalíferos» porque es el grupo que concentra el interés
analítico y el que tiene el problema de continuidad de la sección 6.3: mezclarlo con boratos y
perlita lo escondería. **No es una clasificación oficial**, y por eso `grupo` queda sin tocar:
quien prefiera el corte del portal lo tiene.

Los nombres de las sustancias se conservan **exactamente como los escribe la fuente**, incluido
«Dore Oro y Plata» sin tilde. Corregir la ortografía rompería la trazabilidad contra el archivo
de origen y contra el cotejo cruzado.

## 10. Supuestos y limitaciones

- Se asume que las tres fuentes del portal se refieren al mismo universo —la producción
  declarada en la provincia— porque las tres declaran el mismo organismo y las 83 celdas
  comparables coinciden exactamente. No hay forma de verificarlo más allá de eso.
- No se intentó empalmar con las series provinciales de la **Secretaría de Minería de la
  Nación**, que usa otra metodología y otra clasificación: no cerrarían, y un empalme forzado
  sería peor que dos series separadas.
- El año 2025 se toma como completo porque el portal lo publica sin marca de provisorio. El
  portal no publica ninguna señal de revisión, así que la comparación de los valores de control
  entre corridas es la única forma de detectar que una cifra vieja cambió.
- No se calcula ninguna tasa de variación ni ningún índice: el dataset es el volumen declarado y
  nada más.

## 11. Actualización

El portal cargó esta serie el 19 de noviembre de 2026 y no anuncia frecuencia. Conviene revisar
una vez al año, después del cierre del ejercicio. El procedimiento completo está en
`Actualizar_Produccion_Minera_Salta.md`.
