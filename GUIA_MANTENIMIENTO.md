# Monitor de Indicadores CESS: guía de mantenimiento

Guía para transferir el sitio a otra cuenta, actualizar el tablero y cambiar títulos o copetes.
Complementa a `README.md` (estructura del repositorio) y a `BUILD_NOTES.md` (que el build regenera
en cada corrida).

---

## 1. Qué hay que transferir

### Dentro del repositorio (`sitio-indicadores/`)

Todo lo necesario para reconstruir el sitio está versionado en el repositorio, incluida la carpeta
`datos/`, que contiene los archivos de entrada del build.

| Carpeta o archivo | Para qué sirve |
|---|---|
| `build.py` | Orquesta el build: lee `datos/`, escribe `data/`, la portada, `tema/` y `BUILD_NOTES.md`. |
| `catalog.py` | Títulos, copetes, fuentes, palabras clave, gráficos y KPIs de cada tema. **Casi todo lo que se edita está acá.** |
| `adapters.py` | Lee cada archivo de `datos/` y lo normaliza. Acá se cambia qué archivo usa cada tema. |
| `indicadores.py` | Tabla maestra de indicadores, semáforo y nombres de tabla. |
| `indice_sintetico.py` | Cálculo del índice sintético y texto de la ponderación. |
| `indice_excel.py` | Genera la planilla de descarga del índice (`descargas/`). |
| `programas_pdes.py` | Programas estratégicos del PDES (Figura 3, 2018) y su asignación a cada indicador de la tabla. |
| `priorizados.py` | Los 61 indicadores priorizados por el CESS (`datos/Grilla_61_indicadores_priorizados.xlsx`), qué filas de la tabla los cubren y cuáles faltan. Alimenta el botón «Base diagnóstica» del filtro de la portada. |
| `estrategicos.py` | Los indicadores estratégicos (columna F de `datos/Matriz_indicadores_estrategicos.xlsx` y de `datos/Tabla_1_estrategicos_sociocultural.xlsx`) y qué filas de la tabla los cubren. Alimenta el botón «Indicadores estratégicos». |
| `mapas.py`, `mapas/` | Mapas por región del PDES (31 HTML de Plotly, autocontenidos) y a qué tablero va cada uno. Se muestran al pie del tablero (ver sección 7 bis). |
| `templates/` | Plantillas Jinja2 de la portada, las páginas de tema y el texto fijo de la portada. |
| `assets/js/`, `assets/css/`, `assets/vendor/` | Gráficos, buscador, estilos y librerías (ECharts y MiniSearch, vendorizados; no hay CDN). |
| `datos/` | Archivos de entrada (63). Incluye `datos/metodologia/`, con un `.md` por dataset (fuente, transformaciones, incidencias). |
| `datos/Seleccion_indicadores_indice_sintetico.xlsx` | Selección de indicadores del índice sintético (copia de la planilla de trabajo). |
| `data/`, `tema/`, `index.html`, `descargas/`, `BUILD_NOTES.md` | **Salida del build.** Se regeneran; no se editan a mano. |

La carpeta `Monitor-CESS/` está en `.gitignore`. No es necesaria para el sitio.

### Fuera del repositorio (carpeta de trabajo `G:\Documents\CESS\`)

Estos archivos los usa el equipo para trabajar, pero el build **no** los lee:

| Archivo | Para qué sirve |
|---|---|
| `Indicadores\indice_sintetico\calcular_indice.py` | Copia de trabajo de la planilla del índice. Escribe `G:\Documents\CESS\Índice sintético.xlsx`. |
| `Selección indicadores para Índice Sintético.xlsx` | Planilla de trabajo de la selección. Si cambia, se copia a `datos/Seleccion_indicadores_indice_sintetico.xlsx`. |
| `Cuadros_PBG_Salta (revisar).xlsx` (Drive) | Origen de los pesos por rama del eje Económico-productivo (hoja «Cuadro 103», año 2023). Ver `RAMAS_PBG` en `indice_sintetico.py`. |
| `Indicadores\notas-tecnicas-fuente\fichas.js` | Fuente de los códigos de ficha (I.1, II.8…). El build no la lee: los códigos están cargados a mano en `catalog.py` y en `EXTRA` de `indicadores.py`, y `qc_fichas()` los verifica en cada build. |
| `sectores, objetivos y metas 2024.xlsx` e `Informe Final PDES 2030 - Act 2018.pdf` | Fuentes de las metas 2030: primero la actualización 2024, y si no da meta, el PDES 2018 (ver «Metas 2030» en la sección 5). Las metas se cargan a mano en `catalog.py` y en `EXTRA`. |
| Carpetas de Google Drive (links en `README.md`) | Origen de los datasets. El build nunca va al Drive. |
| `basurales\` | Proyecto aparte (detector de basurales). El sitio no lo usa. |

**Antes de transferir, revisar:**
- Que no haya marcas de conflicto de git en el código: `git grep -n "^<<<<<<< "` no debe devolver nada.
- Que `git status` esté limpio, o que los cambios pendientes estén commiteados.

---

## 2. Requisitos

- Python 3.12 (se usó 3.12.3).
- Paquetes: `pandas` (2.2.2), `jinja2` (3.1.6) y `openpyxl` (3.1.5).
  El repositorio **no tiene `requirements.txt`**; conviene crearlo con esas versiones.
- Git, y GitHub Desktop si se usa para commitear.

Instalación:

```powershell
pip install pandas==2.2.2 jinja2==3.1.6 openpyxl==3.1.5
```

---

## 3. Transferir a la cuenta nueva

Hay dos caminos.

**A. Transferir el repositorio** (conserva el historial):
1. En GitHub, en la cuenta actual: *Settings → Danger zone → Transfer ownership* y elegir la cuenta nueva.
2. La cuenta nueva acepta la transferencia.
3. En la copia local, actualizar la dirección:

```powershell
cd "G:\Documents\CESS\Indicadores\sitio-indicadores"
git remote set-url origin https://github.com/CUENTA_NUEVA/Monitor-beta.git
git fetch origin
```

**B. Repositorio nuevo** (historial completo, sin transferir la cuenta):

```powershell
cd "G:\Documents\CESS\Indicadores\sitio-indicadores"
git remote set-url origin https://github.com/CUENTA_NUEVA/NOMBRE_REPO.git
git push -u origin main
```

**Después de transferir:**
- Si el sitio se publica con GitHub Pages, activarlo otra vez en *Settings → Pages* (rama `main`, carpeta raíz). El repositorio no tiene workflows de GitHub Actions.
- Si la cuenta nueva va a actualizar datos desde Drive, esa cuenta necesita acceso a las carpetas de Drive, o hay que transferirlas. Hoy son propiedad de la cuenta actual.

---

## 4. Actualizar el tablero (procedimiento)

1. **Actualizar las fuentes.** Bajar el archivo nuevo desde la fuente oficial o desde Drive, y reemplazar el de `datos/` con **el mismo nombre**. Si cambia el nombre, cambiarlo también en `adapters.py`.
   El procedimiento de cada dataset está en `datos/metodologia/Actualizar_*.md`.
   Algunos datasets se elaboran con un script fuera del repositorio, en `G:\Documents\CESS\Indicadores\datos-drive\` (por ejemplo `actualizar_produccion_minera_salta.py` y `actualizar_exportaciones_mineras_salta.py`). El script deja el CSV en esa carpeta. Hay que copiarlo a `datos/` con el mismo nombre, junto con su `Metodologia_*.md` y su `Actualizar_*.md`, que van a `datos/metodologia/`.
   **Todo junto:** `datos/metodologia/actualizar_todo.py` corre los scripts de cada fuente, copia a `datos/` lo que cambió y reconstruye el sitio (`python actualizar_todo.py --simular` primero; ver `datos/metodologia/Actualizar_Todo.md`). Los `.py` de cada fuente están en el repositorio, en `datos/metodologia/`, junto al orquestador y a su runbook; git no sube lo que generan (ver `.gitignore`). Las fuentes que se bajan a mano van en `datos/metodologia/fuentes/`. No tiene rutas fijas: encuentra solo la carpeta del sitio subiendo desde la suya, así que sigue funcionando si el repositorio se clona en otra computadora o con otra ruta. Si los scripts están en otra carpeta, `--sitio DIR` o la variable `CESS_SITIO` indican el sitio. Agricultura (`CESS_Agricultura.xlsx`) se regenera con `actualizar_agricultura_salta.py`; el empleo minero, con `actualizar_empleo_minero_salta.py` (solo desde una computadora local). En `CESS_Mineria.xlsx` se siguen cargando a mano los impuestos.
   El IPC (base de los pesos constantes) se baja de la URL de `BUILD_NOTES.md`
   y se guarda como `datos/ipc_noa_mensual.csv`.

2. **Verificar que estén todos los archivos.** Nunca correr el build con archivos faltantes: el build escribe los JSON a medida que avanza y, si se cae a mitad, deja datos incompletos (así se perdieron años de algunos temas en el pasado).

3. **Correr el build:**

```powershell
cd "G:\Documents\CESS\Indicadores\sitio-indicadores"
python build.py
```

   Al final, el build imprime el índice general y los pasos. Revisar que no diga que falta algún archivo. En `BUILD_NOTES.md` quedan las incidencias (valores extremos, años parciales, etc.).

4. **Revisar qué cambió:**

```powershell
git status
git diff --stat -- data/
```

   Los cambios en `data/*.json` deben corresponder solo a los temas actualizados. Si cambia un tema que no se tocó, revisar antes de commitear.

5. **Ver el resultado en el navegador:**

```powershell
python -m http.server 8000
```

   Abrir <http://localhost:8000/>. El servidor es necesario: los gráficos cargan datos con `fetch`, así que no alcanza con abrir el HTML como archivo.

6. **Commitear y publicar.** Con GitHub Desktop, incluir `data/`, `tema/`, `index.html`, `descargas/` y `BUILD_NOTES.md`, además del código que haya cambiado.

**Si cambia la selección del índice sintético:**
1. Copiar la planilla de trabajo a `datos/Seleccion_indicadores_indice_sintetico.xlsx`. Se lee la hoja **«203»** (o la primera, si no existe): «X» en la columna A = índice provincial y en la B = departamental; las columnas «Indicador» y «Frecuencia» se buscan por encabezado.
2. Si entra un indicador nuevo del eje Económico-productivo, asignarle rama del PBG en `RAMA_DE` (o `RAMA_POR_RUBRO`) de `indice_sintetico.py`; sin rama queda fuera y se informa en la planilla.
3. Correr `python build.py`.
4. Para actualizar la copia de trabajo de `G:\Documents\CESS\`, correr `calcular_indice.py` (ver sección 6).

---

## 5. Dónde cambiar títulos y copetes

Casi todo está en `catalog.py`. Los textos fijos de la portada están en `templates/index.html`.

### Sitio, ejes y subejes

| Qué cambiar | Dónde | Campo |
|---|---|---|
| Nombre del sitio, subtítulo e institución (encabezado de la portada) | `catalog.py`, `SITE` | `nombre`, `subtitulo`, `institucion` |
| Nombre y descripción de cada eje del PDES (la descripción aparece en «Explorar por eje del PDES») | `catalog.py`, `EJES_PDES` | `label`, `descr` |
| Nombre de cada subeje | `catalog.py`, en cada tema de `TEMAS` | `subeje` (el orden de los subejes está en `SUBEJE_ORDEN`) |
| Orden de los subejes en la tabla y el listado | `catalog.py`, `SUBEJE_ORDEN` | números de orden |

### Temas (página, menú y buscador)

| Qué cambiar | Dónde | Campo |
|---|---|---|
| Título de la página del tema, del menú y del buscador | `catalog.py`, `TEMAS[i]` | `title` |
| Copete corto (bajo el título de la página del tema) | `catalog.py`, `TEMAS[i]` | `resumen_corto` (si falta, se usa `resumen`) |
| Copete largo (tarjeta del buscador) | `catalog.py`, `TEMAS[i]` | `resumen` |
| Aviso destacado en la página del tema | `catalog.py`, `TEMAS[i]` | `advertencia` |
| Fuente y enlace de la fuente | `catalog.py`, `TEMAS[i]` | `fuente`, `fuente_url` |
| Cobertura temporal | `catalog.py`, `TEMAS[i]` | `cobertura` |
| Palabras que encuentra el buscador | `catalog.py`, `TEMAS[i]` | `keywords` |

No cambiar el `id` de un tema salvo que se quiera cambiar la dirección de su página: determina el nombre de `data/<id>.json` y de `tema/<id>.html`.

### Gráficos

| Qué cambiar | Dónde | Campo |
|---|---|---|
| Título de un gráfico | `catalog.py`, `TEMAS[i]["charts"][j]` | `title` |
| Descripción de un gráfico (texto bajo el título) | `catalog.py`, mismo lugar | `descr` |

### Indicadores (KPIs y tabla maestra)

| Qué cambiar | Dónde | Campo |
|---|---|---|
| Nombre del KPI en la página del tema | `catalog.py`, `TEMAS[i]["kpis"][k]` | `label` |
| Nombre del indicador en la **tabla de indicadores** de la portada | mismo lugar | `tabla_label` (si falta, se usa `label`) |
| Nota al pie del indicador en la tabla | mismo lugar | `tabla_nota` |
| Número de ficha (I.1, II.8…) | mismo lugar | `ficha`; los indicadores extra están en `EXTRA` de `indicadores.py` |
| Meta 2030 y su nota | mismo lugar | `meta_2030`, `meta_2030_nota` (ver «Metas 2030» más abajo) |
| Si subir es bueno o malo (color de la variación y del semáforo) | mismo lugar | `sentido`: `mayor_mejor`, `menor_mejor` o `neutro` |
| Frecuencia con que la **tabla** lee el indicador, sin tocar el tablero | mismo lugar | `tabla_freq` (ver abajo) |
| Indicador que es un % de otro corte de la misma métrica | `EXTRA` de `indicadores.py` | `pct_de` (ver abajo) |
| Programa del PDES (columna «Programa PDES») | `PROGRAMA_INDICADOR` en `programas_pdes.py`, o el propio KPI | `programa`, `programa_area` (ver abajo) |
| Indicadores priorizados (filtro de la portada) | `GRILLA` en `priorizados.py` | `filas`, `nota` (ver abajo) |
| Indicadores estratégicos (filtro de la portada) | `MATRIZ` y `MATRIZ_SOCIO` en `estrategicos.py` | `filas`, `nota` |

La unidad se agrega sola al nombre en la tabla, a partir de la métrica (`_nombre_con_unidad` en `indicadores.py`). No escribir la unidad a mano en `tabla_label` si ya está en la métrica.

**`tabla_freq`.** La tabla de la portada calcula cada indicador con la frecuencia por defecto del primer gráfico del tema que tiene botón de frecuencia. Con `"tabla_freq": "anual"` (o cualquier otro valor de ese botón) la tabla usa otra frecuencia, pero el tablero sigue mostrando la suya. Se usa cuando la meta es anual y el tablero se lee por trimestre. Hoy lo usan:
- producción de petróleo y de gas: la tabla muestra el total del último año completo, y el tablero sigue trimestral;
- empleo registrado agropecuario, en minas y canteras, en la industria manufacturera y en el comercio: promedio anual, por la estacionalidad de los rubros;
- generación de energía renovable: total del último año completo.

Un año con trimestres faltantes queda afuera de la tabla hasta completarse. La columna «Frecuencia» dice entonces «Anual».

**`pct_de`.** Convierte el indicador en el porcentaje que representa sobre la misma métrica con otro `fixed`. Por ejemplo, las exportaciones MOA usan `"fixed": {"gran_rubro": "Manufacturas agropecuarias (MOA)"}` y `"pct_de": {}` para dividir por el total. Va con `"unidad": "%"` y `"display": "nivel"`, así la variación se expresa en puntos porcentuales.

**Programa del PDES.** La columna «Programa PDES» muestra el código de programa estratégico de la Figura 3 del Informe Final PDES 2030 (actualización 2018, pág. 12 del informe). Por ejemplo, Aprender lleva `B.3.a`, «Calidad educativa». Todo está en `programas_pdes.py`:
- **`FIGURA`.** Sectores, ejes, programas e integrados de cada área, transcriptos de la figura.
- **`PROGRAMA_INDICADOR`.** La asignación, con clave «id del tablero + nombre del indicador». El nombre es el de `tabla_label` o `label`; en los montos en pesos constantes va «(pesos constantes)», sin el período base.
  - Si el programa es de otra área, el código va con su área, por ejemplo `("D.2.a", SOC)`.
  - Cada asignación dice si la definió el CESS (`usuario`) o si es una `propuesta` a confirmar.
- **Override en el KPI.** También se puede poner `"programa"` (y `"programa_area"`) en el propio KPI de `catalog.py`, que manda sobre el diccionario.
- **Ejes sin programa.** Se admite un código de eje (`H.2`). El tooltip lo aclara.
- **Programas integrados.** Se escriben con `+` (`A.3+B.1+C.2`).
- **Controles del build.** El build corta si un código no existe en la figura, o si una clave del diccionario ya no coincide con ningún indicador, porque el nombre cambió en `catalog.py`. En ese caso hay que corregir la clave. `BUILD_NOTES.md` lista los indicadores sin programa y cuenta los que quedan como propuesta.

**Filtro de la Tabla de indicadores.** Entre el buscador y «¿Cómo va el plan?» hay tres botones excluyentes: «Indicadores estratégicos» (por defecto), «Base diagnóstica» (los 61 priorizados por el CESS, con los que todavía faltan listados al pie) y «Total indicadores». `?vista=base` o `?vista=total` en la dirección arrancan en esa vista (el enlace viejo `?priorizados=0` abre el total). Sin JavaScript los botones no aparecen y la tabla se ve entera.
- **Los estratégicos.** `datos/Matriz_indicadores_estrategicos.xlsx` es copia de «Matriz_indicadores 09 12.xlsx» (Drive, carpeta Datasets); son estratégicos los que tienen 1 en la columna F. Si el CESS marca o desmarca uno, hay que copiar la planilla de nuevo y actualizar `MATRIZ` en `estrategicos.py` (N°, indicador original y filas de la tabla); el build corta si no coinciden. Los del área sociocultural están en `datos/Tabla_1_estrategicos_sociocultural.xlsx`, copia de «Tabla 1.xlsx» (Drive, carpeta Monitor/09 10): ahí son estratégicos todos los indicadores de la columna F. Si se agrega, quita o reescribe uno, hay que copiar la planilla de nuevo y actualizar `MATRIZ_SOCIO`; el build corta si los textos no coinciden.
- **La grilla.** `datos/Grilla_61_indicadores_priorizados.xlsx` es copia de `G:\Documents\CESS\Grilla 61 indicadores OG.xlsx`. Si el CESS cambia la grilla, hay que copiarla de nuevo con ese nombre y actualizar `GRILLA` en `priorizados.py`, que repite los 61 en el mismo orden.
- **`filas`.** Claves «id del tablero + nombre del indicador», con el mismo formato que en `programas_pdes.py`. Un indicador de la grilla puede ocupar varias filas (los rendimientos son cuatro).
- **Faltantes.** Un indicador con `filas` vacía va al listado del pie. Para incorporarlo: cargar su dato como KPI en `catalog.py` o en `EXTRA`, y escribir su clave en `filas`.
- **`nota`.** Sólo para equivalentes aproximados, como el agua de red, que el sitio publica como su complemento. Se muestra como «≈» junto al nombre, sólo con el filtro encendido.
- **Controles del build.** El build corta si el Excel y `GRILLA` no coinciden fila por fila, o si una clave de `filas` no está en la tabla. `BUILD_NOTES.md` dice cuántos priorizados hay en el sitio y lista los que faltan.

### Metas 2030

- **De dónde salen.** Primero de la actualización 2024 del capítulo económico (`G:\Documents\CESS\sectores, objetivos y metas 2024.xlsx`). Si esa actualización no da meta, o no incluye el indicador, se usa la del **PDES 2018**: tablas 1 a 3 de `Informe Final PDES 2030 - Act 2018.pdf`, págs. 537 a 547 del PDF (numeradas 20 a 30 en el informe).
- **La nota dice cuál de las dos se usó.** Toda meta lleva su `meta_2030_nota` con la fuente, por ejemplo «Meta del PDES 2018: … La actualización 2024 incluye el indicador pero no fija su meta.».
- **Cómo cargarla.** Como número y en la misma unidad que la métrica, nunca como texto. Por ejemplo, 3,1 t/ha va como `3100` si la métrica está en kg/ha. Si el plan fija «menos de 50 %» o «más de 20 %», se carga `50` o `20` y se declara `sentido`.
- **Semáforo.**
  - Avance = (último dato − línea de base) / (meta − línea de base). La línea de base es el dato de 2024 en el mismo período que el último dato.
  - Si el último dato ya cumple la meta, el indicador va en verde aunque la línea de base también la cumpla. Para eso hace falta `sentido`.
  - Si el último dato es de 2024, coincide con la línea de base y el avance da 0 % (pasa con los rendimientos agrícolas y el empleo agropecuario).
- **Formato.** Desde mil millones la meta se compacta igual que el dato, sin redondear la cifra del plan: 2.144.000.000 se lee «2,144 mil M».

### Textos fijos de la portada

| Texto | Dónde |
|---|---|
| Títulos de sección («Resultados», «¿Cómo va el plan?», «Semáforo de metas 2030», «Tabla de indicadores», «Explorar por eje del PDES») | `templates/index.html` |
| Copete del índice («Índice sintético por ejes del PDES.») y vínculo «(Metodología)» | `templates/index.html`, línea 53 |
| Párrafos de metodología del índice (normalización, base, último dato) | `templates/index.html`, bloque `ind-metodo` (líneas 66 a 71) |
| Párrafo de ponderación (también aparece en la planilla) | `PONDERACION` en `indice_sintetico.py`; la portada y la hoja Metodología lo toman de ahí |
| Hoja Metodología de la planilla descargable | `indice_excel.py` |
| Títulos y notas del tablero de líneas del índice | `assets/js/indice.js` |
| Nombres de tema y eje en el menú | `catalog.py` (`title` y `EJES_PDES`) |

### Qué NO cambiar sin revisar el índice sintético

El índice identifica cada indicador por **ficha + nombre de tabla** (`tabla_label` o `label`, con la unidad). La selección (`datos/Seleccion_indicadores_indice_sintetico.xlsx`) usa esos mismos nombres.

Si se cambia el nombre de un indicador seleccionado, el índice **deja de incluirlo** y lo informa como «Marcado en la selección pero no está en el sitio». Para evitarlo, cambiar el nombre también en la columna «Indicador» de la selección, y en la copia de trabajo.

Lo mismo vale para la ficha: si cambia el código, la selección deja de encontrarlo.

---

## 6. Planilla del índice sintético

- **Descarga del sitio:** `descargas/indice-sintetico.xlsx`, generada por `build.py` mediante `indice_excel.py`. Se reescribe solo si cambió su contenido, así que no aparece como modificada en cada build.
- **Copia de trabajo:** `calcular_indice.py` (en `G:\Documents\CESS\Indicadores\indice_sintetico\`) escribe `G:\Documents\CESS\Índice sintético.xlsx` con el mismo cálculo. Antes de correrlo, cerrar la planilla si está abierta en Excel.

```powershell
cd "G:\Documents\CESS\Indicadores\indice_sintetico"
python calcular_indice.py
```

- **Reglas del cálculo:** están en el encabezado de `indice_sintetico.py`. La excepción vigente es el eje Económico-productivo, que pondera por rama del PBG 2023 (`RAMAS_PBG` y `RAMA_DE`).

---

## 7. Agregar un tema nuevo

Resumen de `README.md`:
1. Dejar el archivo en `datos/` y su `.md` metodológico en `datos/metodologia/`.
2. Escribir el adapter en `adapters.py` y registrarlo en `ADAPTERS`.
3. Agregar la entrada en `TEMAS` (`catalog.py`) con `area`, `title`, `resumen`, `fuente`, `cobertura`, `keywords`, `kpis` y `charts`.
4. Correr `python build.py`.

## 7 bis. Mapas al pie de los tableros

Los mapas por región del PDES vienen de la carpeta «Mapas» del Drive compartido del CESS
(<https://drive.google.com/drive/folders/1guVsYSQ571F4M8tjnp8bEajK8gXN9NqQ>). Cada uno es un HTML de
Plotly autocontenido, con la librería y los datos embebidos, que no carga nada de internet. Están
copiados en `mapas/` con nombres sin espacios ni tildes. `mapas.py` dice qué mapas van en cada
tablero y en qué orden. La página del tema los muestra en un recuadro «Mapas» con un selector, o
«Mapa» si hay uno solo, dentro de un iframe.

- **Reemplazar un mapa:** copiar la versión nueva a `mapas/` con el mismo nombre de archivo que
  figura en `mapas.py` y correr `python build.py`.
- **Agregar un mapa:** copiarlo a `mapas/` y sumar `(código, título, archivo)` al tablero que
  corresponda en `MAPAS`. La clave es el `id` del tema en `catalog.py`. El build corta si falta un
  archivo o si el tablero no existe, y avisa los archivos de `mapas/` que no están asignados.
- **Antes de publicar un archivo nuevo, revisarlo.** Abrirlo con un editor y buscar `<script src=`,
  `fetch`, `XMLHttpRequest` fuera de la librería, `<form` y direcciones `http`. Los de 2026-12-15 no
  tienen ninguno.
  - El iframe lleva `allow-same-origin` porque Plotly no dibuja con origen opaco. Por eso no aísla
    del todo al mapa del sitio.
- La plantilla quita el margen de 8 px que trae el `<body>` de cada mapa y lo redibuja al tamaño
  del recuadro. Los archivos no se modifican.
- Pesan unos 1,8 MB cada uno, porque cada archivo repite la librería de Plotly (1,4 MB): la carpeta
  `mapas/` ocupa unos 56 MB.

---

## 8. Pendientes y advertencias

- **Scripts de actualización:** `README.md` cita `scripts/salta_enacom_*.py`, pero la carpeta `scripts/` **no está en el repositorio**. Revisar `datos/metodologia/` para el procedimiento de cada dataset, o recuperar los scripts si existen en otra copia.
- **Transparencia:** el relevamiento de transparencia municipal y provincial lo hizo el equipo con apoyo de IA, sin segundo codificador, y sus evidencias **siguen pendientes de verificación humana**. La salvedad aparece en la página del tema y debe mantenerse hasta cerrar la verificación.
- **Metas 2030 pendientes:**
  - Las metas porcentuales del capítulo económico 2024 («+X %» sobre una línea de base 2018) no se pueden completar, porque esa línea de base nunca se calculó.
  - Del PDES 2018 quedaron sin cargar las metas que no tienen indicador en el Monitor:
    - gastos corrientes sobre ingresos corrientes y su variación: no hay fuente;
    - bioetanol: el dato de alcohol producido no es lo mismo;
    - stock caprino y porcino, faena, productividad de tabaco, vid, caña y pomelo, superficie bajo riego, empresas industriales y gasto en ciencia y tecnología por habitante.
- **Índice sintético:** el índice no tiene meta 2030 (decisión del equipo), y su definición se discute en una reunión del CESS. No cambiar su metodología sin esa instancia.
- **`datos-drive/`:** algunos comentarios de `adapters.py` y `build.py` la mencionan como si el build la leyera. No la lee: el build lee solo `datos/`. La carpeta `G:\Documents\CESS\Indicadores\datos-drive\` sigue existiendo como área de trabajo donde se elaboran datasets nuevos (ver sección 4).
- **Gráficos con huecos:** en un gráfico de líneas con `"huecos": True` (los de producción minera), un año sin dato queda vacío en vez de valer cero. Usarlo cuando la ausencia significa «no declarado» y no «cero».
