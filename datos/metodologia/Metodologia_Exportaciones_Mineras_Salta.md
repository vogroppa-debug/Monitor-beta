# Metodología — Exportaciones mineras de Salta por rubro (2019 – 1° trimestre de 2026)

Documenta `Exportaciones_Mineras_Salta_rubro_anual.csv`, que genera
`actualizar_exportaciones_mineras_salta.py`. Los pasos para actualizarlo están en
`Actualizar_Exportaciones_Mineras_Salta.md`.

Es el complemento en **valor** del dataset de producción física
(`Produccion_Minera_Salta_sustancia_anual.csv`, ver `Metodologia_Produccion_Minera_Salta.md`):
aquél mide volúmenes declarados al canon minero, éste mide dólares exportados.

## 1. Qué es este dataset

El **valor FOB exportado** de los productos mineros de Salta, abierto por grupo y rubro, entre
2019 y el primer trimestre de 2026. Panel completo de **120 filas** = 15 rubros × 8 períodos,
sin fila «Total», así que no hay riesgo de doble conteo.

| grupo | rubros |
|---|---|
| Metalíferos | Cobre, Oro, Plomo |
| No metalíferos | Bentonita, Boratos, Cuarzo, Litio, Sal, Demás minerales n.c.p., Piedras preciosas o semipreciosas |
| Rocas de aplicación | Arcillas dilatadas, Cantos rodados y triturados pétreos, Gránulos/tasquiles y polvo de mármol y arenisca, Mármol travertino, Perlita |

## 2. Por qué no es redundante con el tema `exportaciones` del sitio

El Monitor ya publica las exportaciones de Salta a partir del INDEC (COMEX, provincia de
origen). Pero **el secreto estadístico del INDEC esconde el oro de Salta en tres de los cinco
años que cubre esa base**: el valor queda dentro de «Manufacturas de origen industrial
(confidencial)» y no se puede separar.

| año | serie provincial, Oro | INDEC «Piedras y metales preciosos» | |
|---|---|---|---|
| 2021 | 167,326 | — | bajo secreto: el rubro no aparece |
| **2022** | **213,582** | **213,632** | **+0,02 %** |
| 2023 | 204,200 | 193,415 | −5,28 % |
| 2024 | 218,691 | — | bajo secreto |
| 2025 | 297,200 | — | bajo secreto |

Millones de dólares FOB. 2019 y 2020 quedan fuera porque la base del INDEC que tiene el repo
arranca en 2021.

**En 2022 las dos fuentes coinciden prácticamente al dólar**: 50.000 dólares de diferencia sobre
213 millones. Coincidir a cuatro cifras significativas no es casualidad: confirma que las dos
series miden el mismo flujo. La diferencia de 2023 (10,8 millones) queda informada y sin
corregir; puede deberse a una revisión o a una clasificación distinta de una partida, y no hay
forma de dirimirlo con lo publicado.

El cotejo corre en cada actualización y **distingue explícitamente los años no comparables de
los años con diferencia**, que es la parte que importa: contar un año tapado por el secreto como
«diferencia del 100 %» sería un error de lectura.

## 3. Fuente

Portal de datos abiertos de la Provincia de Salta (`datospublicos.salta.gob.ar`, CKAN),
organismo **Ministerio de Producción y Minería**, licencia **CC-BY**, dataset
`exportaciones-mineras-grupo-rubro-salta-2019-2026`, archivo
`05_exportaciones_mineras_rubro_salta_2019_2026.csv`. La fuente que declara el propio archivo es
**«DGE y Censo de Salta / INDEC»**.

Fecha de obtención: **7 de diciembre de 2026**. El recurso se resuelve por la API de CKAN
(`package_show`), no por URL fija. Hay URL de respaldo, y el script avisa como incidencia si
tiene que usarla.

## 4. Formato numérico detectado

Acá la comprobación no es un trámite. El valor del **cobre en 2024 es `2.371`**: leído en
configuración latina sería 2.371 millones de dólares, y en inglesa 2,371 millones. Son dos
números que se diferencian por mil.

| columna | configuración | criterio |
|---|---|---|
| `valor_fob_millones_usd` | **inglesa** | sólo puntos, con 1, 2 y 3 decimales: los de uno y dos dígitos no pueden agrupar de a tres, así que el punto es decimal |

Ninguna celda del archivo contiene una coma, así que no hay separador de miles que interpretar y
la regla del último separador no hace falta. La evidencia positiva son los valores de uno y dos
decimales que conviven con los de tres: `1.9`, `18.14`, `0.0`, `51.3`.

Corroboración por coherencia de la serie: el oro de 2024 vale 218,691 millones entre 204,2
(2023) y 297,2 (2025); si el punto fuera separador de miles, 2.371 del cobre convertiría a ese
rubro en el mayor exportador de la provincia, lo que contradice el resto de la serie (1,9 en
2022, 5,5 en 2023, 3,9 en 2025).

El script decide la configuración **a nivel de columna**, imprime el criterio en cada corrida y
rechaza cualquier celda que traiga una coma en vez de adivinar.

## 5. Transformaciones aplicadas

Ninguna toca los números.

1. **`periodo` se parte en tres columnas.** El original mezcla siete años con un trimestre
   («1° Trimestre 2026»), y quien sume o grafique por esa columna compara tres meses contra años
   enteros. La salida conserva la etiqueta original en `periodo` y agrega:
   - `anio` (entero), para ordenar y filtrar;
   - `cobertura`, con valores `Anual` (105 filas) y `1° trimestre` (15 filas).

   **Filtrando `cobertura == "Anual"` queda la serie comparable.**
2. **`cifra_provisoria` pasa a `provisorio`**, 0/1. Es constante por período: 0 hasta 2023, 1
   desde 2024 (45 filas).
3. **`.0` decorativo eliminado**: `2.0` se escribe `2`; los decimales genuinos se conservan
   (`213.582`).
4. **Columna `fuente` del origen descartada**: es la misma cadena en las 120 filas y vive acá.
5. **Ni los vacíos ni los ceros se tocan** (ver sección 6).

Esquema de salida:

```
anio,periodo,cobertura,provisorio,grupo_minero,rubro,valor_fob_millones_usd
```

Convenciones del repositorio: separador `,`, decimal `.`, sin separador de miles, UTF-8 con BOM,
fin de línea CRLF. El rubro «Gránulos, tasquiles y polvo de mármol y arenisca» lleva una coma
adentro y queda entrecomillado, igual que en el origen.

## 6. Cero y vacío no son lo mismo

Es la diferencia más importante con el dataset de producción física, donde **no hay un solo
cero** y toda ausencia es una celda vacía. Acá conviven los dos:

| | celdas | qué significa |
|---|---|---|
| valor positivo | 55 | exportación registrada |
| **cero explícito** (`0`) | **12** | exportación registrada que redondea a cero: menos de 50.000 dólares |
| **vacía** | **53** | sin exportación registrada en el período |

Confundirlos cambia los promedios y las series. El script los cuenta por separado en cada
corrida y los dos son valores de control.

Un caso ilustrativo: la **Bentonita** no tiene dato en ninguno de los ocho períodos, mientras el
**Cuarzo** tiene un único registro, un `0.0` en 2022. El primero nunca exportó; el segundo
exportó algo que no llega al redondeo.

## 7. Qué mide, y qué no

- **Es valor, no volumen.** Para el volumen físico está el dataset de producción.
- **Son dólares FOB corrientes, sin deflactar.** La serie no está en dólares constantes y no se
  construyó así: el crecimiento que muestra incluye el efecto de los precios internacionales,
  que en el oro y el litio fue grande en el período.
- **No tiene apertura por país de destino.** El portal no la publica para la serie minera. La
  base del INDEC sí la tiene, pero sólo para lo que no está bajo secreto estadístico (en 2022 y
  2023, el 100 % del rubro «Piedras y metales preciosos» fue a Estados Unidos, consistente con
  doré enviado a refinería).
- **2024, 2025 y el primer trimestre de 2026 son cifras provisorias** según la propia fuente.
- **Lo exportado en un año no es lo producido en ese año**: hay existencias y desfasajes de
  embarque.

## 8. Control de plausibilidad contra la producción física

El script cruza las dos series mineras y publica el **precio implícito por onza** del doré:
el valor exportado de «Oro» dividido por las onzas de «Dore Oro y Plata» del dataset de
producción.

| año | US$/onza implícito |
|---|---|
| 2020 | 1.637 |
| 2021 | 1.509 |
| 2022 | 1.646 |
| 2023 | 1.749 |
| 2024 | 2.057 |
| 2025 | 2.941 |

**No es una verificación, es una orientación**, y así está impreso en el script: el doré no es
oro puro, y lo exportado en un año no coincide con lo producido. Lo que muestra es que las dos
series están en el mismo orden de magnitud y que el implícito sigue la trayectoria del precio
internacional del oro, quedando por debajo —como corresponde a un producto sin refinar—. Si
alguna vez ese cociente se despegara, sería señal de que una de las dos series cambió de
definición.

## 9. Verificaciones

Resultado de la corrida del 7 de diciembre de 2026:

| verificación | resultado |
|---|---|
| Formato numérico de la columna de valor | inglesa, 0 valores sin parsear |
| **Cotejo contra el INDEC** | 2 años comparables (+0,02 % y −5,28 %), 3 bajo secreto estadístico |
| Panel completo | 15 × 8 = 120 filas, 0 faltantes, 0 repetidas, 0 filas «Total» |
| Cero vs vacío | 55 positivas, 12 ceros, 53 vacías |
| `provisorio` constante por período | 0 períodos mezclados |
| Saltos de orden de magnitud | 0 |
| Valores de control | **12 de 12** |

Valores de control fijos:

| control | valor |
|---|---|
| Filas · rubros · períodos | 120 · 15 · 8 |
| Celdas vacías · ceros explícitos | 53 · 12 |
| Oro 2022 | 213,582 M US$ |
| Boratos 2019 | 31,142 M US$ |
| Litio 2025 | 134,3 M US$ |
| Total minero 2019 | 49,775 M US$ |
| Total minero 2025 | 502,5 M US$ |
| Total 1° trimestre 2026 | 202,3 M US$ |
| Cotejo INDEC 2022, diferencia | 0,02 % |

**Estos valores cambian cuando el portal publica un período nuevo.** Si cambian los períodos ya
publicados —y las cifras de 2024 en adelante son provisorias, así que puede pasar— el organismo
revisó la serie, y eso hay que mirarlo antes de actualizar la lista `CONTROLES` del script y las
tablas de este documento.

## 10. Lo que cuenta la serie

A diferencia del dataset de producción física, acá **la unidad es única y los totales sí son
sumables**:

| período | metalíferos | no metalíferos | rocas de aplicación | total |
|---|---|---|---|---|
| 2019 | 0,0 | 49,4 | 0,4 | **49,8** |
| 2020 | 17,9 | 47,2 | 0,3 | **65,4** |
| 2021 | 167,3 | 60,0 | 0,6 | **227,9** |
| 2022 | 215,7 | 80,4 | 0,9 | **297,0** |
| 2023 | 209,7 | 94,3 | 1,1 | **305,1** |
| 2024 | 221,6 | 93,7 | 0,8 | **316,1** |
| 2025 | 303,1 | 198,6 | 0,8 | **502,5** |
| 1° trim. 2026 | 107,6 | 94,5 | 0,2 | **202,3** |

Millones de dólares FOB corrientes.

Las exportaciones mineras de Salta pasaron de **49,8 millones en 2019 a 502,5 en 2025: diez
veces en seis años**. El primer trimestre de 2026 lleva 202,3 millones, el 40 % de todo 2025 en
tres meses.

El salto tiene dos motores y se ven por separado en el cuadro:

- **El oro**, que no existía en 2019, aparece en 2020 con 17,9 millones y llega a 297,2 en 2025.
  Es la puesta en marcha del proyecto Lindero, el mismo quiebre que se ve en la producción
  física (de 10.935 a 110.861 onzas entre 2020 y 2021).
- **El litio**, que venía creciendo despacio —18,1 millones en 2019, 41,7 en 2024— y se triplica
  a **134,3 en 2025**, con 79,4 millones sólo en el primer trimestre de 2026. En valor exportado
  el litio no tiene el problema de discontinuidad que sí tiene en la serie física, donde la
  forma mineral declarada cambia de un año a otro.

Las **rocas de aplicación son marginales en exportación**: nunca llegaron a 1,1 millones de
dólares en un año, pese a ser volúmenes grandes en la serie física. Es un producto de mercado
interno.

## 11. Supuestos y limitaciones

- Se asume que el rubro «Oro» de esta serie y el rubro «Piedras y metales preciosos» del INDEC
  miden el mismo flujo. La coincidencia de 2022 al 0,02 % lo respalda; la diferencia de 2023 del
  5,28 % queda sin explicar y se informa.
- No se intentó reconciliar los rubros mineros de esta serie con la nomenclatura de rubros del
  INDEC más allá del oro: el litio y los boratos caen dentro de «Productos químicos
  inorgánicos», que incluye otras cosas, y no se pueden separar con lo publicado.
- El primer trimestre de 2026 se conserva en el dataset en vez de descartarse, porque es
  información válida; la columna `cobertura` existe justamente para que nadie lo sume contra un
  año.
- No se deflactó ni se pasó a dólares constantes: la serie es FOB corriente y así se publica.

## 12. Actualización

El portal cargó esta serie el 19 de noviembre de 2026 y no anuncia frecuencia. Como incluye un
trimestre parcial, conviene revisar dos veces al año. El procedimiento está en
`Actualizar_Exportaciones_Mineras_Salta.md`.
