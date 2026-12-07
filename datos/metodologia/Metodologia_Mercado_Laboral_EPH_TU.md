# Metodología — Mercado laboral de Salta, EPH Total Urbano (terceros trimestres)

Dataset: `Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv`
Script: `actualizar_mercado_laboral_eph_tu.py`
Corrida de referencia: 2 de diciembre de 2026.

---

## 1. Qué operativo es éste, y por qué no es el otro

La **EPH continua** releva 31 aglomerados urbanos cuatro veces al año. Salta es uno de ellos
—aglomerado 23, el Gran Salta—; **el resto urbano de la provincia no se releva** en ese operativo.

La **EPH Total Urbano** es el operativo del **tercer trimestre** que amplía la muestra para cubrir
las localidades urbanas de 2.000 habitantes o más. En su base aparecen **54 aglomerados** en vez
de 32, y para Salta se abren dos dominios:

| código de aglomerado | dominio |
|---|---|
| 23 | Gran Salta |
| **55** | **Resto Salta** (el resto urbano de la provincia) |
| 23 + 55 | Total provincia (urbano) |

**El Resto Salta no es un apéndice**: desde 2022 su población supera a la del Gran Salta.

| tercer trimestre | Gran Salta | Resto Salta |
|---|---|---|
| 2016 | 606.152 | 581.891 |
| 2020 | 637.319 | 624.080 |
| 2025 | 673.936 | **675.400** |

Publicar sólo el aglomerado, que es lo único que permite la EPH continua, deja afuera a la mitad
de la provincia urbana.

### Por qué se descartó la API del INDEC

El pedido original apuntaba a `api.indec.gob.ar/datasets/mercado_trabajo_eph`. No sirve, por dos
motivos independientes:

1. **Exige autenticación.** La documentación del catálogo es explícita: todos los endpoints de
   datos piden un JWT en el header `Authorization: Bearer`, y el token se obtiene registrando una
   cuenta con correo, verificándola con un código OTP y generándolo desde el perfil.
2. **Aunque se tuviera el token, no trae el resto urbano.** Ese dataset publica las tasas de la
   EPH continua, con los 31 aglomerados y sus agregados regionales. El resto urbano no está
   porque no se releva.

Esa API sigue siendo la vía correcta si alguna vez se quiere la serie **trimestral** del
aglomerado Salta —cuatro observaciones por año en vez de una—, pero es otro dato.

---

## 2. Fuente

| | |
|---|---|
| Operativo | Encuesta Permanente de Hogares — Total Urbano, tercer trimestre |
| Organismo | INDEC |
| Bases | usuarias, públicas, **sin autenticación** |
| URL | `https://www.indec.gob.ar/ftp/cuadros/menusuperior/eahu/EPH_Tot_Urbano_3T_<año>.zip` |
| Cobertura | **10 terceros trimestres: 2016 a 2025** |

Cada zip trae `personas_tot.urb_3T_<año>.txt` y la base de hogares, con separador `;` y encoding
latin-1.

**Una trampa de la fuente:** la forma del zip cambia entre años. El de 2025 trae los `.txt` en la
raíz; el de 2024, dentro de una subcarpeta. El script busca el archivo que empieza con
`personas` dentro del zip y lo lee en memoria, en vez de componer una ruta. De paso, no extrae
nada: los diez años descomprimidos pesan 340 MB y el caché se queda en los 42 MB de los zips.

La base del año en curso aparece con varios meses de retraso: al 2 de diciembre de 2026 la del
3T-2026 todavía no está publicada, y el script lo informa sin tratarlo como error.

---

## 3. Definiciones

Las del INDEC, idénticas a las de la sintaxis de Stata del CESS. Todo ponderado por `PONDERA`.

| concepto | variable |
|---|---|
| activo (PEA) | `ESTADO` en (1, 2) |
| ocupado | `ESTADO == 1` |
| desocupado | `ESTADO == 2` |
| subocupado | `INTENSI == 1` |
| ocupado pleno | `INTENSI == 2` |
| sobreocupado | `INTENSI == 3` |
| ocupado demandante de empleo | ocupado con `PP03J == 1` |
| mujer / varón | `CH04` = 2 / 1 |
| edad | `CH06` |
| jefe o jefa de hogar | `CH03 == 1` |
| patrón · cuenta propia · asalariado | ocupado con `CAT_OCUP` = 1 · 2 · 3 |
| trabajador familiar sin remuneración | ocupado con `CAT_OCUP == 4` |
| con descuento jubilatorio | `PP07H == 1` |
| **asalariado sin descuento jubilatorio** | asalariado con `PP07H != 1` |

### Denominadores

Es donde se equivocan la mayoría de las reproducciones, así que va explícito:

| tasa | numerador | denominador |
|---|---|---|
| actividad | PEA | **población** del universo |
| empleo | ocupados | **población** del universo |
| desocupación | desocupados | **PEA** del universo |
| subocupación | subocupados | **PEA** |
| ocupados demandantes | ocupados que buscan otro empleo | **PEA** |
| ocupados plenos | ocupados plenos | **PEA** |
| sobreocupación | sobreocupados | **PEA** |
| asalariados sin descuento jubilatorio | asalariados informales | **ocupados** (la definición del CESS) |
| ídem, segunda versión | asalariados informales | **asalariados** |

Comprobación: en el 3T-2024, Total provincia, actividad 0,4326 y empleo 0,4095. La desocupación
sobre población sería 0,0231; sobre PEA, 0,0231 / 0,4326 = **0,0534**, que es exactamente lo que
publica el Excel de referencia.

### Los diez universos

Población total · población de 14 años y más · mujeres de 14 y más · varones de 14 y más · jefas
de hogar · jefes de hogar · mujeres de 14 a 29 · mujeres de 30 a 64 · varones de 14 a 29 ·
varones de 30 a 64.

Las jefaturas de hogar van **sin filtro de edad**, como en la sintaxis original.

---

## 4. Cotejo contra las cifras publicadas por el INDEC

El control externo. El INDEC publica, en *«EPH total urbano. Principales tasas del tercer
trimestre de 2025»* (Informes técnicos Vol. 10 n° 37), un cuadro por provincia con las cinco
tasas principales y los últimos cinco años. Comparado contra lo calculado acá:

> **25 de 25 celdas exactas.** Cinco tasas × cinco años, sin una sola diferencia.

| 3T-2025, Salta | INDEC | calculado |
|---|---|---|
| Tasa de actividad | 42,9 | 42,9 |
| Tasa de empleo | 40,6 | 40,6 |
| Tasa de desocupación | 5,4 | 5,4 |
| Ocupados demandantes de empleo | 16,1 | 16,1 |
| Tasa de subocupación | 11,5 | 11,5 |

El mismo resultado en 2021, 2022, 2023 y 2024. El informe confirma además la estructura de
dominios: su anexo metodológico lista, para Salta, **«Salta» y «Resto de Salta»**, que son los
aglomerados 23 y 55.

**Qué cubre este cotejo y qué no.** Cubre el **total provincial**. Quedan fuera tres cosas:

1. **El corte Gran Salta / Resto Salta.** El informe publica el total provincial urbano; el
   desagregado por aglomerado aparece sólo como nombre en el anexo, sin cifras. Ese corte se
   verifica contra el Excel del CESS (sección 5).
2. **Los asalariados sin descuento jubilatorio.** El informe del Total Urbano no trae
   informalidad: la palabra aparece una sola vez, en el glosario.
3. **La categoría ocupacional.** El informe no la publica.

El cotejo corre en cada actualización, con las cifras del informe incorporadas al script.

---

## 5. Cotejo contra la implementación de referencia del CESS

El CESS ya calculaba estas tasas con `CESS/EPH/Mercado Laboral EPH TOT URB.do` y volcaba los
resultados a mano en el Excel homónimo. Ese Excel es el patrón contra el que se valida este
dataset.

El script compara **celda por celda** la hoja «Tasas Especificas»: 10 años × 3 dominios ×
10 universos × 3 tasas (actividad, empleo y desocupación).

> **900 celdas comparadas, 0 diferencias.**
> Mayor desvío: **0,000001**, en la tasa de empleo de las mujeres de 30 a 64 años del Gran Salta
> en 2023. Es redondeo.

Es la verificación principal de este dataset: el cálculo en Python reproduce exactamente el de
Stata, en toda la grilla y en los diez años.

La verificación **queda corriendo** en cada actualización. Si el Excel no está en su lugar, el
script lo informa como incidencia y sigue, pero entonces el dataset se publica sin su control
más fuerte.

---

## 6. Esquema del CSV

6.000 filas = 10 años × 3 dominios × 10 universos × 20 indicadores: nueve tasas y once
cantidades en personas.

```
anio,trimestre,dominio,aglomerado_cod,universo,indicador,unidad,valor,casos,poblacion_expandida
```

| columna | contenido |
|---|---|
| `anio`, `trimestre` | el año y el 3, que es el único trimestre del operativo |
| `dominio` | Total provincia · Gran Salta · Resto Salta |
| `aglomerado_cod` | `23+55` · `23` · `55`, el código de la EPH |
| `universo` | uno de los diez de arriba |
| `indicador` | una de las 7 tasas o una de las 5 cantidades |
| `unidad` | `proporción` (0 a 1) o `personas` |
| `valor` | el dato |
| **`casos`** | **observaciones sin ponderar del universo** |
| `poblacion_expandida` | el denominador ponderado |

Las cantidades —población, PEA, ocupados, desocupados, subocupados, asalariados con y sin
descuento jubilatorio, patrones, cuenta propia y trabajadores familiares— se publican en
personas para que cualquiera pueda recalcular cualquier cociente sin volver a la microdata.
Las cuatro categorías ocupacionales suman exactamente el total de ocupados: verificado en
las treinta combinaciones de año y dominio, con diferencia cero.

### Sobre el nombre «asalariados sin descuento jubilatorio»

**No se llama «tasa de informalidad» a propósito.** Ese nombre designa el indicador oficial
del INDEC, que mide *ocupación principal informal*: un concepto más amplio, que incluye a
los cuentapropistas no registrados y da alrededor del 43 % a nivel nacional. Lo que se mide
acá es más estrecho y más concreto —asalariados a los que no se les descuenta jubilación— y
confundirlos llevaría a comparar cosas distintas.

### Por qué está la columna `casos`

No está en el Excel de referencia, y es la columna más importante del archivo. El Resto Salta
tiene entre 1.161 y 2.279 observaciones según el año; un corte como «mujeres de 14 a 29 años»
se apoya en una fracción de eso. **Sin saber cuántos casos hay detrás, una tasa de un corte fino
no se puede interpretar.**

En este dataset el corte más chico tiene **147 casos** (Resto Salta), de modo que ninguno queda
por debajo del umbral de 30 que vigila el script. Pero el umbral queda puesto para la próxima
actualización.

**Atención con 2020:** la muestra del Resto Salta cae a **1.161 casos**, la mitad de un año
normal, por las restricciones del relevamiento durante la pandemia. Las tasas de ese año,
sobre todo en los cortes por sexo y edad, son bastante menos precisas que las del resto de la
serie.

---

## 7. Formato numérico

| comprobación | resultado |
|---|---|
| valores que no parsean | **0** |
| celdas numéricas con coma | **0** |
| tasas fuera del rango 0–1 | **0** |
| `PEA = ocupados + desocupados` | **0 desvíos** |
| encoding | UTF-8 con BOM, **0 mojibake** |

Las bases de origen vienen con separador `;` y decimal `.`; la salida se normaliza a `,` y `.`,
que es la convención del repositorio.

---

## 8. Valores de control

| control | valor |
|---|---|
| Años (terceros trimestres) · dominios · universos | 10 · 3 · 10 |
| Gran Salta 2025: casos · personas | 1.882 · 673.936 |
| Resto Salta 2025: casos · personas | 1.752 · 675.400 |
| Actividad 2024: Total · Gran · Resto | 0,4326 · 0,4586 · 0,4064 |
| Empleo 2024: Total · Gran · Resto | 0,4095 · — · 0,3843 |
| Desocupación 2024, Total provincia | 0,0534 |

**Resultado de la corrida del 7-dic-2026: 13 de 13 controles exactos, 25 de 25 celdas contra
el INDEC, 900 de 900 contra el Excel del CESS y las cuatro categorías ocupacionales cerrando
contra el total de ocupados en las treinta combinaciones, con diferencia cero. Sin
incidencias.**

### Un error propio, encontrado al verificar contra el INDEC

El **resumen de consola** del script imprimía 6,7 % de desocupación para 2022 donde el INDEC
publica 6,6. El CSV siempre estuvo bien —guarda 0,066488—: el error estaba en la función del
resumen, que redondeaba a cuatro decimales antes de formatear a uno, y 0,0665 sube a 6,7.
Afectaba sólo a lo que se veía en pantalla, nunca al dato publicado, y está corregido.

---

## 9. La serie

Tasa de actividad y de desocupación, en porcentaje, tercer trimestre de cada año:

| año | actividad: Total | Gran Salta | Resto Salta | desocupación: Total | Gran Salta | Resto Salta |
|---|---|---|---|---|---|---|
| 2016 | 41,3 | 41,7 | 40,9 | 9,6 | 7,5 | 11,7 |
| 2017 | 43,6 | 46,1 | 41,0 | 9,1 | 8,5 | 9,8 |
| 2018 | 45,0 | 47,2 | 42,6 | 9,4 | 9,1 | 9,9 |
| 2019 | 44,1 | 48,0 | 40,2 | 9,0 | 8,8 | 9,2 |
| 2020 | 44,2 | 44,9 | 43,5 | 11,7 | 10,9 | 12,6 |
| 2021 | 43,0 | 45,2 | 40,9 | 7,1 | 7,0 | 7,2 |
| 2022 | 42,8 | 44,8 | 40,9 | 6,7 | 7,4 | 5,8 |
| 2023 | 44,9 | 45,6 | 44,1 | 6,0 | 4,8 | 7,3 |
| 2024 | 43,3 | 45,9 | 40,6 | 5,3 | 5,2 | 5,5 |
| 2025 | 42,9 | 44,1 | 41,7 | 5,4 | 5,5 | 5,3 |

Lo que se ve y la EPH continua no deja ver:

- **La brecha de participación entre el aglomerado y el resto urbano es persistente**: el Gran
  Salta tiene una tasa de actividad más alta que el Resto Salta en los diez años, con un máximo
  de 7,8 puntos en 2019. Se achica en 2025 a 2,4 puntos.
- **La desocupación cambió de lado.** Hasta 2021 era más alta en el Resto Salta (11,7 contra
  7,5 en 2016); entre 2022 y 2025 las dos convergen alrededor del 5 %.
- **El desempleo juvenil sigue muy desigual**: en 2025 las mujeres de 14 a 29 años tienen 14,4 %
  de desocupación en el Resto Salta contra 7,0 % en el Gran Salta.
- **La actividad femenina converge y vuelve a separarse**: la brecha entre dominios era de
  6,2 puntos en 2016, se cerró a 0,2 en 2020 y volvió a 3,6 en 2025.

---

## 10. Supuestos y limitaciones

- **Una observación por año.** El operativo es del tercer trimestre; no hay serie trimestral para
  el resto urbano, y comparar un tercer trimestre con otro trimestre de la EPH continua mezcla
  operativos distintos.
- **Es urbano, no provincial.** Cubre localidades de 2.000 habitantes o más: la población rural
  dispersa queda afuera de los tres dominios, incluido el «Total provincia», que es el total
  **urbano** de la provincia.
- **Las tasas son proporciones muestrales** y tienen error de muestreo, que este dataset **no
  calcula**. El INDEC publica los coeficientes de variación por aglomerado en documentos aparte.
  La columna `casos` es lo mínimo para no leer de más un corte chico; no la reemplaza.
- **2020 tiene la mitad de muestra** en el Resto Salta.
- **El cotejo contra el INDEC cubre el total provincial, no el corte por aglomerado.** El
  informe oficial publica la provincia; Gran Salta y Resto Salta por separado sólo se pueden
  contrastar contra la implementación del CESS, que este cálculo reproduce exactamente.
- **Los asalariados sin descuento jubilatorio y la categoría ocupacional no tienen
  contraparte publicada** en este operativo: se verifican sólo contra el Excel del CESS.
- **La clasificación de subocupación, ocupación plena y sobreocupación** sale de `INTENSI`, que
  la propia fuente construye; no se recalcula desde las horas trabajadas.
