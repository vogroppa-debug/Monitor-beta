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
1. Copiar la planilla de trabajo a `datos/Seleccion_indicadores_indice_sintetico.xlsx`.
2. Correr `python build.py`.
3. Para actualizar la copia de trabajo de `G:\Documents\CESS\`, correr `calcular_indice.py` (ver sección 6).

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
| Meta 2030 y su nota | mismo lugar | `meta_2030`, `meta_2030_nota` |

La unidad se agrega sola al nombre en la tabla, a partir de la métrica (`_nombre_con_unidad` en `indicadores.py`). No escribir la unidad a mano en `tabla_label` si ya está en la métrica.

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

Si se cambia el nombre de un indicador seleccionado, el índice **deja de incluirlo** y lo informa como «Marcado en la selección pero no está en el sitio». Para evitarlo, cambiar el nombre también en la columna C de la selección, y en la copia de trabajo.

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

---

## 8. Pendientes y advertencias

- **Scripts de actualización:** `README.md` cita `scripts/salta_enacom_*.py`, pero la carpeta `scripts/` **no está en el repositorio**. Revisar `datos/metodologia/` para el procedimiento de cada dataset, o recuperar los scripts si existen en otra copia.
- **Transparencia:** el relevamiento de transparencia municipal y provincial lo hizo el equipo con apoyo de IA, sin segundo codificador, y sus evidencias **siguen pendientes de verificación humana**. La salvedad aparece en la página del tema y debe mantenerse hasta cerrar la verificación.
- **Metas 2030:** solo tienen serie y meta cargadas empleo minero (≥5 % anual) y generación eléctrica (5 % anual). Las demás metas porcentuales del capítulo económico 2024 no se pueden completar: la línea de base 2018 nunca se calculó.
- **Índice sintético:** el índice no tiene meta 2030 (decisión del equipo), y su definición se discute en una reunión del CESS. No cambiar su metodología sin esa instancia.
- **Comentarios desactualizados:** algunos comentarios de `adapters.py` y `build.py` mencionan `datos-drive/`, que ya no existe. Los datos están todos en `datos/`.
