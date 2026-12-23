# Actualización — todos los tableros de una vez (`actualizar_todo.py`)

Corre en orden los 49 scripts de actualización de la carpeta de scripts —uno por cada runbook
`Actualizar_*.md`—, copia a la carpeta `datos/` del sitio los archivos que el sitio lee y, si alguno
cambió, reconstruye el sitio con `build.py`. Un script que falla no frena a los demás.

Vive en el repositorio, en `datos/metodologia/`, junto a los runbooks y a los `.py` de cada fuente:
todo se baja con `git pull`. Por ejemplo:

```powershell
cd C:\Users\HP\Documents\CESS\Monitor-beta\datos\metodologia
python actualizar_todo.py --simular
python actualizar_todo.py
```

## Carpetas: no hay rutas fijas

Al arrancar imprime las dos carpetas que usa y de dónde las sacó; también quedan en el resumen.

- **Carpeta de scripts** (los `.py`, los runbooks, `fuentes/` y `logs/`; ahí escriben los scripts):
  `--scripts DIR`; si no, la variable de entorno `CESS_SCRIPTS`; si no, la carpeta donde está
  `actualizar_todo.py`.
- **Carpeta del sitio** (la que tiene `build.py`): `--sitio DIR`; si no, la variable `CESS_SITIO`;
  si no, la primera carpeta hacia arriba de la de scripts que tenga `build.py` y `catalog.py` (desde
  `Monitor-beta\datos\metodologia` encuentra `Monitor-beta\`); si no, una carpeta hermana llamada
  `sitio-indicadores` o `Monitor-beta` (el esquema viejo, `datos-drive\` al lado de
  `sitio-indicadores\`).

Así, si el repositorio se clona en otra computadora o con otro nombre de usuario, funciona sin
tocar nada. Si los scripts quedan en otra carpeta fuera del repositorio, basta con indicar el sitio
una vez:

```powershell
setx CESS_SITIO "C:\Users\...\Monitor-beta"
```

(`setx` vale para las consolas que se abran después.) Si no encuentra el sitio, corta y lo dice.

Git no sube lo que generan los scripts en `datos/metodologia/` (`fuentes/`, `logs/`, los `.csv` y
`.xlsx`: ver `.gitignore`); sí los runbooks y los `.py`. Las fuentes que se bajan a mano (los
documentos de salud, las planillas de gestión municipal, etc.) van en `datos/metodologia/fuentes/`,
como antes en `datos-drive/fuentes/`. Lo que el sitio lee se copia a `datos/` y eso sí va al
repositorio.

Los scripts que leen algo del sitio (supermercados, el IPC NOA; ENACOM internet, la serie
departamental para continuarla) lo buscan con la misma regla, y este orquestador les pasa su
carpeta en la variable `CESS_SITIO`. Los comandos `Copy-Item G:\...` que quedan en algunos runbooks
son del procedimiento manual anterior: este orquestador los reemplaza.

Al terminar imprime un resumen y lo deja en `logs\<fecha_hora>\resumen.md`, junto con un log por
script. Sale con código 1 si algún script falló; una fuente manual pendiente no cuenta como falla.

## Por qué hace falta: `build.py` solo no actualiza nada

`build.py` sólo lee lo que ya está en la carpeta `datos/` del sitio y regenera las páginas. Los
datos nuevos llegan en dos pasos que antes eran manuales: correr el script de cada fuente, que
escribe en la carpeta de scripts, y copiar el resultado a `datos/`. Este script hace las dos cosas y
después llama al build.

## Opciones

| opción | qué hace |
|---|---|
| `--listar` | muestra el registro: cada clave, su script, qué copia al sitio y qué requiere |
| `--simular` | revisa requisitos y muestra qué correría, sin correr ni tocar nada |
| `--solo CLAVE ...` | corre sólo esas claves (las de `--listar`) |
| `--excluir CLAVE ...` | saltea esas claves |
| `--solo-tableros` | sólo los scripts que alimentan el sitio |
| `--incluir exportadores_tradenet` | suma el padrón de exportadores, que no corre por defecto |
| `--sin-refrescar` | reusa lo ya descargado: rápido, pero no trae datos nuevos |
| `--sin-ipc` | no refresca el IPC NOA compartido |
| `--sin-copiar` | no toca la carpeta `datos/` del sitio (tampoco el IPC) |
| `--sin-build` | copia pero no reconstruye el sitio |
| `--forzar-build` | reconstruye aunque no haya cambiado nada |
| `--scripts DIR` | carpeta de los scripts (o la variable `CESS_SCRIPTS`); por defecto, la de este archivo |
| `--sitio DIR` | carpeta del sitio, la que tiene `build.py` (o la variable `CESS_SITIO`); por defecto se busca sola |
| `--gee-proyecto ID` | bosques por departamento con Earth Engine (o la variable `CESS_GEE_PROYECTO`) |

Antes de la primera corrida completa conviene un `--simular`. Para una corrida corta, sin las dos
descargas pesadas:

```powershell
python actualizar_todo.py --excluir energia_departamento energia_area educacion_nacion
```

## La primera corrida es larga

Nueve scripts guardaban su caché en una carpeta de OneDrive que ya no existe, así que nunca se
corrieron desde la carpeta de scripts y no tienen nada descargado. La primera vez bajan todo:

- **Energía** (`energia_departamento`): un archivo por pozo por año desde 2018, varios GB. Tiene
  180 minutos de tope.
- **Educación (bases nacionales)**: unos 180 MB.
- El resto, entre segundos y pocos minutos.

Las siguientes corridas reusan lo que no cambia y sólo vuelven a bajar lo reciente.

## Cómo decide qué volver a bajar

| refresco | scripts | qué pasa |
|---|---|---|
| `flag` | cemento, azúcar, electricidad, emisiones, mercado laboral, obras públicas, seguridad vial, vehículos, producción minera, exportaciones INDEC y mineras, permisos de construcción, AIF DNAP, BCRA (depósitos, puntos de acceso y préstamos agropecuarios), ENACOM (internet e ICC), ENARGAS, OEDE (empresas y empleo en informática), áreas protegidas, agricultura, empleo minero, generación CAMMESA, recursos a municipios | se les pasa `--refrescar` |
| `auto` | supermercados, aeropuerto, recaudación AAEE, resultado fiscal | el script decide solo: rebaja los años recientes, o lee el índice de la fuente y baja sólo los informes que faltan |
| `aparta` | ganadería, OEDE, vitivinicultura, energía, exportadores | su caché no sabía refrescarse: se renombra a `.anterior` antes de correr. Si el script anda, lo viejo se borra; si falla, se restituye tal como estaba |
| — | presupuesto (3), educación, bosques, salud, transparencia, gestión municipal, hábitat (cloacas e IPV), PBG, IHH de exportaciones | fuentes de años cerrados, que se agregan a mano o, en el IHH, derivadas de la base que acaba de bajar exportaciones INDEC |

**Exportaciones del INDEC** con `--refrescar` pide un byte de cada paquete anual que tiene en
caché para saber su tamaño, y sólo vuelve a bajar el que cambió: una corrida sin novedades no
baja nada.

Varios de los nuevos (BCRA, CAMMESA, DNAP, ENACOM) también evitan las descargas grandes cuando
no hay novedades: el BCRA rebaja sólo los dos últimos años de depósitos y el archivo de puntos de
acceso por entidad (~110 MB) sólo cuando hay meses nuevos; CAMMESA baja una base (~40 MB) sólo si
publicó una más nueva que la de caché.

**Energía aparta sólo el padrón de pozos y los dos últimos años**: los años cerrados no cambian y
cada archivo pesa cientos de MB. Los dos scripts de energía comparten caché, y lo que aparta el
primero no lo vuelve a apartar el segundo.

Los scripts viejos guardan su caché relativa a la carpeta desde la que corren, así que cada uno
corre en su propia carpeta de trabajo bajo `fuentes/` (`fuentes/oede`, `fuentes/energia`,
`fuentes/presupuesto_salta`…). Sus resultados igual se escriben en la carpeta de scripts.

**El IPC NOA va primero.** El script de supermercados corre con `--actualizar-ipc`, que refresca
`datos/ipc_noa_mensual.csv` del sitio: es el deflactor de todos los tableros en pesos
constantes. El propio script se niega a escribir si la API devuelve menos meses que los que ya hay.

## Qué copia al sitio, y cuándo no

Sólo copia un archivo si el script terminó bien **y lo reescribió en esta corrida**; si es idéntico
al del sitio, no lo toca. Así un script que anduvo pero dejó un archivo viejo no pisa nada.

Si un script terminó bien pero no reescribió lo que el sitio lee, el resumen lo marca en
«Terminaron bien pero no reescribieron». **Casi siempre es un nombre de archivo con un rango de
años que se corrió** y que el adaptador del sitio todavía no conoce. Pasa con:

- ganadería (`…_2012-2025.csv`), salud (`…_2020-2025.csv` y otros), bosques (`…_1985-2025.csv`);
- ejecución por objeto y finalidad-función (`…_2021-2025.xlsx`), cuando se agrega un año a `URLS`.

En esos casos hay que actualizar el nombre en `adapters.py` del sitio y en el registro de
`actualizar_todo.py`.

**Series que acumulan.** El departamental del ICC (`ENACOM_ICC_Salta_departamentos.csv`) suma un
trimestre por corrida, porque ENACOM sólo publica el último por localidad: el script lee la versión
anterior en la carpeta de scripts y le agrega la nueva. Si ahí no está, el orquestador la
copia antes desde `datos/` del sitio (campo `semillas` del registro) y lo anota en el log,
para no perder la historia.

No hace falta resguardar lo que se pisa en `datos/` del sitio: el sitio está bajo git.

## Lo que necesita a alguien

| clave | qué hace falta |
|---|---|
| `salud` | bajar los dos archivos del Ministerio a `fuentes\` (sección 1 de su runbook). Sin ellos queda **pendiente** |
| `transparencia_*` | recalculan desde las planillas cargadas a mano: correrlos no releva nada nuevo |
| `gestion_municipal` | recalcula desde la matriz de capacidades de gestión municipal y `puente_municipios.csv`, que tienen que estar en `fuentes\`; sin ellos queda **pendiente**. Copia al sitio las series provincial, regional y municipal (tablero «Planificación y capacidades de gestión municipal»). Un año nuevo se agrega a mano (`HASTA` en el script); como el año va en el nombre de los CSV, hay que actualizar también los tres nombres de `al_sitio` en el registro |
| `habitat` | recalcula desde la planilla del equipo TAT («Territorio, Ambiente y Turismo … .xlsx»), que tiene que estar en `fuentes\`; sin ella queda **pendiente**. Copia al sitio los CSV de cloacas (censos), EPH urbana e IPV por departamento (tablero «Hábitat e infraestructura básica»). Un año nuevo llega con una nueva versión de la planilla |
| `pbg` | recalcula desde `fuentes\Cuadros_PBG_Salta.xlsx`, la transcripción del documento «Producto Bruto Geográfico» del CESS; sin ella queda **pendiente**. Copia al sitio `PBG_Salta_VAB_rama.csv` (tablero «Producto Bruto Geográfico»). Lista aparte las discrepancias internas conocidas del documento; una nueva sale como incidencia |
| `bosques` | sin `--gee-proyecto` sólo rehace la serie provincial; una colección nueva de MapBiomas se configura a mano en el script |
| `ejecucion_objeto`, `finalidad_funcion`, `transferencias` | cada año nuevo se agrega a mano en `URLS` |
| `educacion_departamentos` | `YEARS` llega a 2024 en el código |
| `energia_*` | `FALLBACK` llega a 2026: el año siguiente necesita su `resource_id` |
| `recursos_municipios` | las páginas por año de la Contaduría están fijas en `PAGINAS`: cuando 2025 pase al índice de años anteriores, hay que agregar su `page_id` |

`exportadores_tradenet` no corre por defecto: el padrón es acumulativo y cada corrida agrega una toma
con la fecha del día, después de recorrer las 2.663 fichas del servidor de Cancillería. Va sólo con
`--incluir exportadores_tradenet`, y en ese caso se aparta el caché para que la toma sea nueva.

## Lo que este proceso no actualiza

El sitio también lee estos archivos, pero **ningún script de la carpeta de scripts los produce**: siguen
siendo manuales y el resumen lo recuerda en cada corrida.

| archivo | tema |
|---|---|
| `Salta_turismo_EOH_mensual.csv` | turismo (la EOH del INDEC se discontinuó en 2025-11) |
| `CESS_Mineria.xlsx` | minería: impuestos pagados |
| `Dimension_*_vf.xlsx`, `Indicadores_*.xlsx`, `Seleccion_indicadores_indice_sintetico.xlsx` | temas `pdes-*` e índice sintético |
| `Series_anuales_indicadores_Salta.xlsx` | asistencia escolar y tasa de empleo de los censos |
| `EOH_pernoctes_*_datosgobar.csv`, `EOH_viajeros_*_datosgobar.csv` | turismo 2019-2020 (carga única) |
| `Salta_permisos_construccion_DGE_*.csv`, `Salta_permisos_edificacion_DGE_*.csv` | construcción 2019-2020 (portal de datos abiertos de Salta) |
| `Grilla_61_indicadores_priorizados.xlsx`, `Matriz_indicadores_estrategicos.xlsx` | filtro de la Tabla de indicadores de la portada |

Dos runbooks no se corren a propósito (`RUNBOOKS_MANUALES` en el script), así que no aparecen como
«sin registrar»: `Actualizar_Censos_Asistencia_Empleo_Salta.md` (se recalcula a mano con cada censo)
y `Actualizar_Turismo_EOH_2019_2020.md` (carga única desde los cuadros del INDEC).

## Las nueve series que dejaron de ser manuales (diciembre de 2026)

Hasta diciembre de 2026 estos archivos se actualizaban a mano: sus scripts originales vivían en
otra unidad y se perdieron. Se reescribieron a partir de los documentos que describían cada fuente
y se verificaron contra los archivos que leía el sitio:

| clave | runbook | verificación contra la versión anterior |
|---|---|---|
| `recaudacion_aaee` | `Actualizar_Recaudacion_AAEE_CM_Salta.md` | período común idéntico; suma hasta 2026-09 |
| `resultado_fiscal` | `Actualizar_Resultado_Fiscal_Salta_AIF.md` | período común igual salvo el redondeo a pesos de la versión anterior; suma hasta 2026-08 |
| `permisos_construccion` | `Actualizar_Permisos_Construccion_INDEC.md` | Salta idéntico; el INDEC revisó el total del país de 2026-03 y 2026-04; suma hasta 2026-08 |
| `aif_dnap` | `Actualizar_AIF_DNAP.md` | idéntico byte a byte |
| `enacom_internet` | `Actualizar_ENACOM_Internet.md` | los cuatro archivos idénticos byte a byte |
| `generacion_cammesa` | `Actualizar_Generacion_CAMMESA_Salta.md` | MWh del período común idénticos; suma hasta 2026-10 |
| `bcra_depositos` | `Actualizar_BCRA_Dep_Pres_Localidad_Salta.md` | idéntico salvo 2025-T1, que el BCRA revisó (+0,06 % en préstamos); suma 2026-T3 |
| `bcra_puntos_acceso` | `Actualizar_BCRA_Puntos_Acceso_Salta.md` | departamental idéntico con los archivos de la mañana; el mismo día el BCRA publicó hasta 2026-06 y revisó 2022-2025; suma la tasa provincial |
| `recursos_municipios` | `Actualizar_Recursos_Municipios_Salta.md` | idéntico byte a byte; la fuente no publica 2023-09 a 2023-12 |

Además:

- El tablero **financiero** sumaba las tasas de puntos de acceso de todos los tipos (incluido el
  TOTAL) y de todos los departamentos para mostrar «Salta». Ahora publica cajeros + sucursales +
  TAS, sin agentes (el BCRA cambió su conteo en 2025-11), y la tasa provincial que calcula
  `bcra_puntos_acceso` (Salta 2025: 6,9; Anta 2025: de 27,4 a 7,3).
- El viejo `actualizar_generacion_salta.py` (bajaba otro Excel de CAMMESA, sin verificar el
  certificado, a un archivo que el sitio no leía) y su runbook pasaron a `fuentes\obsoletos\`.
- Los scripts de recaudación y resultado fiscal desactivaban la verificación del certificado y
  escribían en OneDrive; ahora verifican y escriben en `datos-drive/`.

## Las seis series que se sumaron el 22/12/2026

| clave | runbook | qué copia al sitio |
|---|---|---|
| `enargas_gas` | `Actualizar_ENARGAS_Usuarios_Gas_Salta.md` | `ENARGAS_Usuarios_Gas_Salta_trimestral.csv` |
| `enacom_icc` | `Actualizar_ENACOM_ICC_Salta.md` | `ENACOM_ICC_Salta_trimestral.csv`, `ENACOM_ICC_Salta_departamentos.csv` |
| `oede_empresas` | `Actualizar_OEDE_Empresas_Salta.md` | `OEDE_Empresas_Salta_rama_anual.csv` |
| `oede_informatica` | `Actualizar_OEDE_Empleo_Informatica_Salta.md` | `OEDE_Empleo_Informatica_Salta_trimestral.csv` |
| `bcra_prestamos_agro` | `Actualizar_BCRA_Prestamos_Agro_Salta.md` | `BCRA_Prestamos_Agro_Salta_trimestral.csv` |
| `areas_protegidas` | `Actualizar_Areas_Protegidas_Salta.md` | `Areas_Protegidas_Salta.csv` |

Los seis se probaron con `--refrescar` el 22/12/2026: bajaron de nuevo sus fuentes y produjeron
archivos idénticos byte a byte a los del sitio. El ICC necesita además `numpy` y `lxml`.

## Cambios que hubo que hacer en los scripts

Para que los 30 runbooks originales tuvieran su `.py` se extrajo el bloque «Script completo» de los 18 que lo
tenían sólo dentro del `.md`. En cada caso el `.py` es **idéntico** al bloque del runbook, y
`actualizar_todo.py` lo verifica en cada corrida: si alguien edita uno sin el otro, avisa.

Dos correcciones, hechas en el `.py` y en el runbook a la vez:

- **Nueve scripts escribían en `C:\Users\Usuario\OneDrive\Consultoría\CESS\Indicadores`**, una
  carpeta que ya no existe; varios la habrían creado sin avisar y dejado ahí los resultados.
  Ahora escriben en la carpeta del script, `datos-drive/`: educación por departamento, ejecución
  por objeto, finalidad-función, transferencias, ganadería, vitivinicultura, OEDE y los dos de
  energía.
- **Exportaciones del INDEC** tenía la ruta del `.xlsb` como marcador (`...\`) y la lista de hojas
  fija. Ahora baja solo el paquete anual a `fuentes\indec_comex\` (prueba los años de mayor a
  menor y se queda con el primero que trae la base por provincia con el año completo), elige solo
  las hojas desde 2021, coteja el total contra `etotna{aa}.csv` y termina con código 3 si no
  consigue ninguna base: sin red y sin caché queda **pendiente** y los demás siguen.

## Agregar un script nuevo

1. Crear el `.py` en la carpeta de scripts con el mismo código que el bloque de su runbook.
2. Sumar una entrada a `REGISTRO` en `actualizar_todo.py`: clave, runbook, script, grupo, qué copia
   al sitio y cómo se refresca.

Un runbook `Actualizar_*.md` que no está en el registro no se corre, pero `--listar`, `--simular` y
el resumen lo nombran.

## Script completo

Es el mismo archivo que `actualizar_todo.py`, copiado acá para que el runbook se
sostenga solo.

```python
# -*- coding: utf-8 -*-
"""
Actualiza todos los tableros del Monitor de Indicadores del CESS.

Corre en orden cada script de actualizacion de la carpeta de scripts (uno por runbook
Actualizar_*.md), copia a la carpeta datos/ del sitio los archivos que el sitio lee y, si alguno
cambio, corre build.py. Un script que falla no frena a los demas.

Carpetas (no hay rutas fijas; se pueden mover y renombrar):
- de scripts: --scripts DIR, si no la variable CESS_SCRIPTS, si no la carpeta de este archivo.
  Ahi estan los .py, los runbooks, fuentes/ y logs/; ahi escriben los scripts.
- del sitio (la que tiene build.py): --sitio DIR, si no la variable CESS_SITIO, si no la primera
  carpeta hacia arriba de la de scripts que tenga build.py y catalog.py (con el repositorio,
  Monitor-beta/datos/metodologia -> Monitor-beta/), si no una carpeta hermana sitio-indicadores
  o Monitor-beta (el esquema viejo datos-drive/ + sitio-indicadores/).

    python actualizar_todo.py                       todo lo automatizable, copia y build
    python actualizar_todo.py --listar              que corre, que alimenta y que requiere
    python actualizar_todo.py --simular             revisa requisitos sin correr nada
    python actualizar_todo.py --solo cemento anac   solo esas claves (ver --listar)
    python actualizar_todo.py --excluir energia_departamento
    python actualizar_todo.py --solo-tableros       sin los scripts que no alimentan el sitio
    python actualizar_todo.py --incluir exportadores_tradenet
    python actualizar_todo.py --sin-refrescar       reusa lo ya descargado
    python actualizar_todo.py --sin-ipc             no toca el IPC NOA compartido
    python actualizar_todo.py --sin-copiar          no toca la carpeta datos/ del sitio
    python actualizar_todo.py --sitio D:\\Monitor-beta  indica a mano la carpeta del sitio
    python actualizar_todo.py --sin-build           copia pero no reconstruye el sitio
    python actualizar_todo.py --forzar-build        reconstruye aunque no haya cambios
    python actualizar_todo.py --gee-proyecto ee-x   bosques por departamento con Earth Engine

Cada corrida deja un log por script y un resumen.md en logs/<fecha_hora>/.
Sale con codigo 1 si algun script fallo; las fuentes manuales pendientes no cuentan como fallo.
"""
import argparse
import datetime
import hashlib
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import time

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8")

# Carpetas: las fija fijar_carpetas() al arrancar (ver el encabezado). AQUI es la de scripts.
AQUI = os.path.dirname(os.path.abspath(__file__))
SITIO = DATOS_SITIO = IPC_SITIO = None
ORIGEN_CARPETAS = {}


def es_sitio(d):
    return bool(d) and os.path.isfile(os.path.join(d, "build.py")) and \
        os.path.isfile(os.path.join(d, "catalog.py"))


def buscar_sitio(scripts):
    """La primera carpeta hacia arriba con build.py y catalog.py; si no, una hermana con el
    nombre del esquema viejo o del repositorio."""
    d = scripts
    while True:
        if es_sitio(d):
            return d, "encontrada hacia arriba de la carpeta de scripts"
        arriba = os.path.dirname(d)
        if arriba == d:
            break
        d = arriba
    for nombre in ("sitio-indicadores", "Monitor-beta"):
        d = os.path.join(os.path.dirname(scripts), nombre)
        if es_sitio(d):
            return d, "carpeta hermana %s" % nombre
    return None, ""


def fijar_carpetas(scripts=None, sitio=None, exigir_sitio=True):
    """Resuelve las carpetas de scripts y del sitio. Corta con un mensaje si no halla el sitio
    (salvo con exigir_sitio=False, para --listar)."""
    global AQUI, SITIO, DATOS_SITIO, IPC_SITIO
    if scripts:
        AQUI, o_scripts = scripts, "--scripts"
    elif os.environ.get("CESS_SCRIPTS"):
        AQUI, o_scripts = os.environ["CESS_SCRIPTS"], "variable CESS_SCRIPTS"
    else:
        AQUI, o_scripts = os.path.dirname(os.path.abspath(__file__)), "carpeta de actualizar_todo.py"
    AQUI = os.path.abspath(AQUI)
    if not os.path.isdir(AQUI):
        sys.exit("No existe la carpeta de scripts %s (%s)." % (AQUI, o_scripts))
    if sitio:
        SITIO, o_sitio = os.path.abspath(sitio), "--sitio"
    elif os.environ.get("CESS_SITIO"):
        SITIO, o_sitio = os.path.abspath(os.environ["CESS_SITIO"]), "variable CESS_SITIO"
    else:
        SITIO, o_sitio = buscar_sitio(AQUI)
    if not es_sitio(SITIO) and not exigir_sitio:
        return
    if not es_sitio(SITIO):
        sys.exit("No encuentro la carpeta del sitio (la que tiene build.py y catalog.py)%s.\n"
                 "Indicala con --sitio, por ejemplo:\n"
                 "    python actualizar_todo.py --sitio \"C:\\Users\\...\\Monitor-beta\" --simular\n"
                 "o fijala una vez para siempre (Windows, en una consola nueva despues):\n"
                 "    setx CESS_SITIO \"C:\\Users\\...\\Monitor-beta\""
                 % (" en %s (%s)" % (SITIO, o_sitio) if SITIO else ""))
    DATOS_SITIO = os.path.join(SITIO, "datos")
    IPC_SITIO = os.path.join(DATOS_SITIO, "ipc_noa_mensual.csv")
    ORIGEN_CARPETAS.update(scripts=o_scripts, sitio=o_sitio)


def mostrar_carpetas():
    print("Carpeta de scripts: %s  (%s)" % (AQUI, ORIGEN_CARPETAS["scripts"]))
    print("Carpeta del sitio:  %s  (%s)\n" % (SITIO, ORIGEN_CARPETAS["sitio"]))
HOY = datetime.date.today()

# Paquetes que no son de la biblioteca estandar: nombre de import -> nombre en pip
PIP = {"pandas": "pandas", "openpyxl": "openpyxl", "xlrd": "xlrd", "pdfplumber": "pdfplumber",
       "requests": "requests", "pyxlsb": "pyxlsb", "docx": "python-docx", "ee": "earthengine-api",
       "numpy": "numpy", "lxml": "lxml"}

# Archivos que el sitio lee y que NINGUN script de la carpeta de scripts produce: este proceso no los
# actualiza. Se listan para que no se den por actualizados.
SIN_SCRIPT = [
    ("Salta_turismo_EOH_mensual.csv", "turismo"),
    ("CESS_Mineria.xlsx", "mineria: impuestos pagados"),
    ("Dimension_*_vf.xlsx, Indicadores_*.xlsx, Seleccion_indicadores_indice_sintetico.xlsx",
     "temas pdes-* e indice sintetico"),
    ("Series_anuales_indicadores_Salta.xlsx", "asistencia escolar y tasa de empleo de los censos"),
    ("EOH_pernoctes_*_datosgobar.csv, EOH_viajeros_*_datosgobar.csv", "turismo 2019-2020 (carga unica)"),
    ("Salta_permisos_construccion_DGE_*.csv, Salta_permisos_edificacion_DGE_*.csv",
     "construccion 2019-2020 (portal de datos abiertos de Salta)"),
    ("Grilla_61_indicadores_priorizados.xlsx, Matriz_indicadores_estrategicos.xlsx, "
     "Tabla_1_estrategicos_sociocultural.xlsx",
     "filtro de la Tabla de indicadores de la portada"),
]

# Runbooks que a proposito no estan en el registro: no tienen script o el script es de una sola
# vez. No se listan como "sin registrar".
RUNBOOKS_MANUALES = {
    "Actualizar_Censos_Asistencia_Empleo_Salta.md": "se recalcula a mano con cada censo nacional",
    "Actualizar_Turismo_EOH_2019_2020.md": "carga unica de 2019-2020 desde los cuadros del INDEC",
}


# --------------------------------------------------------------------------- requisitos manuales

def req_salud():
    import glob
    docs = glob.glob(os.path.join(AQUI, "fuentes", "*.docx"))
    pdfs = [p for p in glob.glob(os.path.join(AQUI, "fuentes", "*.pdf")) if "internaci" in p.lower()]
    if not docs or not pdfs:
        return ("faltan los dos archivos del Ministerio de Salud en fuentes/ (.docx de estadisticas "
                "y .pdf de internacion; seccion 1 de Actualizar_Salud_Estadisticas_Vitales_Salta.md)")


def req_planilla(nombre):
    def f():
        if not os.path.exists(os.path.join(AQUI, nombre)):
            return "falta la planilla de relevamiento %s" % nombre
    return f


def req_gestion_municipal():
    import glob
    f = os.path.join(AQUI, "fuentes")
    falta = []
    if not glob.glob(os.path.join(f, "*atriz*gestión municipal*.xlsx")):
        falta.append("la matriz de capacidades de gestión municipal (.xlsx)")
    if not os.path.exists(os.path.join(f, "puente_municipios.csv")):
        falta.append("puente_municipios.csv")
    if falta:
        return "falta en fuentes/: " + " y ".join(falta)


def req_fuente(patron, descripcion):
    """Requisito: un archivo de fuentes/ que coincida con `patron` (glob)."""
    def f():
        import glob
        if not glob.glob(os.path.join(AQUI, "fuentes", patron)):
            return "falta en fuentes/: " + descripcion
    return f


def refresco_energia():
    """Solo se vuelven a bajar el padron de pozos y los dos ultimos anios: los cerrados no cambian
    y cada archivo anual por pozo pesa cientos de MB."""
    base = "fuentes/energia/cache_energia/"
    return [base + "capitulo-iv-pozos.csv"] + [base + "prod_%d.csv" % a for a in (HOY.year, HOY.year - 1)]


# ------------------------------------------------------------------------------------- registro
# refresco: "flag"  -> el script acepta --refrescar
#           "auto"  -> el script decide solo que volver a bajar
#           None    -> sus fuentes son de anios cerrados o se agregan a mano
#           lista o funcion -> rutas (relativas a la carpeta de scripts) que se apartan para forzar la descarga
# trabajo:  carpeta de trabajo para los scripts que guardan su cache relativa al directorio actual
# al_sitio: lo que se copia a la carpeta datos/ del sitio; opcionales: idem, pero puede no reescribirse
# grupo:    "sitio" alimenta el sitio; "otros" no; "opcional" solo con --incluir o --solo

# semillas: archivos que el script acumula (lee la version anterior y le suma lo nuevo). Si faltan
#           en la carpeta de scripts se copian antes desde datos/ del sitio, para no perder la historia.

def S(clave, runbook, script, grupo, al_sitio=(), args=(), refresco=None, trabajo=None,
      modulos=(), requisito=None, minutos=30, opcionales=(), pendiente_si=None, nota="", semillas=()):
    return dict(clave=clave, runbook=runbook, script=script, grupo=grupo, al_sitio=list(al_sitio),
                args=list(args), refresco=refresco, trabajo=trabajo, modulos=list(modulos),
                requisito=requisito, minutos=minutos, opcionales=list(opcionales),
                pendiente_si=pendiente_si, nota=nota, semillas=list(semillas))


REGISTRO = [
    # El IPC NOA va primero: es el deflactor de todo el sitio y lo refresca este script.
    S("supermercados", "Actualizar_Supermercados_INDEC.md", "actualizar_supermercados_indec.py", "sitio",
      ["Supermercados_INDEC_jurisdiccion_mensual.csv"], refresco="auto", modulos=["openpyxl", "xlrd"],
      nota="con --actualizar-ipc refresca datos/ipc_noa_mensual.csv del sitio"),
    S("cemento", "Actualizar_Cemento_AFCP.md", "actualizar_cemento_afcp.py", "sitio",
      ["Despachos_cemento_AFCP_provincia_mensual.csv"], refresco="flag"),
    S("azucar", "Actualizar_Azucar_Alcohol_CAA.md", "actualizar_azucar_alcohol_caa.py", "sitio",
      ["Produccion_sucroalcoholera_CAA_ingenio_anual.csv"], refresco="flag", modulos=["openpyxl"]),
    S("electricidad", "Actualizar_Electricidad_No_Residencial_Salta.md",
      "actualizar_electricidad_no_residencial_salta.py", "sitio",
      ["Electricidad_No_Residencial_Salta_departamento_mensual.csv"], refresco="flag"),
    S("emisiones", "Actualizar_Emisiones_GEI_CIAM.md", "actualizar_emisiones_gei_ciam.py", "sitio",
      ["Emisiones_GEI_Salta_sector_subsector_gas_anual.csv", "Emisiones_GEI_jurisdiccion_sector_anual.csv"],
      refresco="flag"),
    S("mercado_laboral", "Actualizar_Mercado_Laboral_EPH_TU.md", "actualizar_mercado_laboral_eph_tu.py", "sitio",
      ["Mercado_Laboral_EPH_TotalUrbano_Salta_3T.csv"], refresco="flag", modulos=["openpyxl"]),
    S("obras_publicas", "Actualizar_Obras_Publicas_Salta.md", "actualizar_obras_publicas_salta.py", "sitio",
      ["Obras_Publicas_Salta_padron_clasificado.csv"], refresco="flag"),
    S("seguridad_vial", "Actualizar_Seguridad_Vial_ANSV.md", "actualizar_seguridad_vial_ansv.py", "sitio",
      ["Siniestralidad_vial_ANSV_jurisdiccion_anual.csv"], refresco="flag", modulos=["pdfplumber"]),
    S("vehiculos", "Actualizar_Vehiculos_DNRPA.md", "actualizar_vehiculos_dnrpa.py", "sitio",
      ["Vehiculos_DNRPA_patentamiento_jurisdiccion_mensual.csv",
       "Vehiculos_DNRPA_parque_automotor_jurisdiccion_mensual.csv"], refresco="flag"),
    S("aeropuerto", "Actualizar_Salta_aeropuerto_ANAC.md", "actualizar_aeropuerto_anac.py", "sitio",
      ["Salta_aeropuerto_ANAC_series_mensual.csv", "Salta_aeropuerto_ANAC_aterrizajes_mensual.csv"],
      refresco="auto", modulos=["openpyxl"]),
    S("produccion_minera", "Actualizar_Produccion_Minera_Salta.md", "actualizar_produccion_minera_salta.py",
      "sitio", ["Produccion_Minera_Salta_sustancia_anual.csv"], refresco="flag"),
    S("exportaciones_indec", "Actualizar_Salta_exportaciones_INDEC.md",
      "actualizar_salta_exportaciones_indec.py", "sitio",
      ["Salta_exportaciones_INDEC_rubro_destino_desde_2021.csv"], refresco="flag", modulos=["pyxlsb"],
      pendiente_si=3, nota="baja solo el paquete anual; sale con 3 si no consigue la base provincial"),
    S("permisos_construccion", "Actualizar_Permisos_Construccion_INDEC.md",
      "actualizar_permisos_construccion_indec.py", "sitio",
      ["Salta_permisos_construccion_INDEC_municipio_mensual.csv",
       "Salta_permisos_construccion_INDEC_totales_mensual.csv"],
      refresco="flag", modulos=["openpyxl"], pendiente_si=3),
    S("recaudacion_aaee", "Actualizar_Recaudacion_AAEE_CM_Salta.md", "actualizar_recaudacion_aaee_cm_salta.py",
      "sitio", ["Recaudacion_AAEE_ConvenioMultilateral_Salta_por_letra_desde_2021.csv"],
      refresco="auto", modulos=["pandas", "pdfplumber"],
      nota="lee el manifiesto de la DGR y baja solo los informes que faltan"),
    S("resultado_fiscal", "Actualizar_Resultado_Fiscal_Salta_AIF.md", "actualizar_resultado_fiscal_salta_aif.py",
      "sitio", ["Resultado_Fiscal_Salta_AIF_mensual_desde_2021.csv"],
      refresco="auto", modulos=["pandas", "pdfplumber"],
      nota="lee la pagina de Presupuesto y baja solo los esquemas que faltan"),
    S("aif_dnap", "Actualizar_AIF_DNAP.md", "actualizar_aif_dnap.py", "sitio", ["Salta_AIF_DNAP_anual.csv"],
      refresco="flag", modulos=["pandas", "openpyxl"], pendiente_si=3,
      nota="serie anual: cambia una vez por anio, cuando la DNAP publica el anio cerrado"),
    S("bcra_depositos", "Actualizar_BCRA_Dep_Pres_Localidad_Salta.md", "actualizar_bcra_dep_pres_localidad_salta.py",
      "sitio", ["BCRA_dep_pres_localidad_Salta.csv"], refresco="flag", modulos=["pandas", "xlrd"],
      pendiente_si=3, minutos=60, nota="el servidor del BCRA es lento; con --refrescar rebaja solo los dos ultimos anios"),
    S("bcra_puntos_acceso", "Actualizar_BCRA_Puntos_Acceso_Salta.md", "actualizar_bcra_puntos_acceso_salta.py",
      "sitio", ["BCRA_IF_Salta_puntos_acceso_10000_adultos.csv",
                "BCRA_IF_Salta_puntos_acceso_provincia_mensual.csv"],
      refresco="flag", modulos=["pandas", "requests"], pendiente_si=3, minutos=60,
      nota="el archivo por entidad (~110 MB) se baja solo cuando hay meses nuevos"),
    S("enacom_internet", "Actualizar_ENACOM_Internet.md", "actualizar_enacom_internet.py", "sitio",
      ["ENACOM_internet_accesos_tecnologia_provincias.csv", "ENACOM_internet_penetracion_provincias.csv",
       "ENACOM_internet_velocidad_media_provincias.csv", "ENACOM_internet_departamentos_Salta.csv"],
      refresco="flag", modulos=["pandas"], pendiente_si=3,
      nota="el departamental acumula trimestres: ENACOM publica solo el ultimo por localidad"),
    S("recursos_municipios", "Actualizar_Recursos_Municipios_Salta.md", "actualizar_recursos_municipios_salta.py",
      "sitio", ["Salta_recursos_municipios_mensual.csv"], refresco="flag", modulos=["pdfplumber"],
      pendiente_si=3, nota="paginas por anio fijas en PAGINAS: cuando 2025 pase a anios anteriores se agrega a mano"),
    S("generacion_cammesa", "Actualizar_Generacion_CAMMESA_Salta.md", "actualizar_generacion_cammesa_salta.py",
      "sitio", ["Salta_generacion_CAMMESA_central_mensual.csv", "Salta_generacion_CAMMESA_fuente_mensual.csv",
                "Salta_generacion_CAMMESA_potencia_instalada.csv"],
      refresco="flag", modulos=["pandas", "openpyxl", "requests"], pendiente_si=3,
      nota="baja ~40 MB cuando CAMMESA publica una base nueva; usa build_salta_electricidad.py"),
    # Despues de produccion minera y del INDEC: los usa para sus dos cotejos.
    S("exportaciones_mineras", "Actualizar_Exportaciones_Mineras_Salta.md",
      "actualizar_exportaciones_mineras_salta.py", "sitio",
      ["Exportaciones_Mineras_Salta_rubro_anual.csv"], refresco="flag"),
    S("exportaciones_hhi", "Actualizar_Salta_exportaciones_HHI.md", "actualizar_exportaciones_hhi.py", "sitio",
      ["Salta_exportaciones_HHI_rubro_destino_anual.csv"], modulos=["pandas", "pyxlsb"], pendiente_si=3,
      nota="derivado: lee la base del INDEC que deja exportaciones_indec en fuentes/indec_comex"),
    S("ganaderia", "Actualizar_Ganaderia_Bovina_Salta.md", "actualizar_ganaderia_bovina_salta.py", "sitio",
      ["Ganaderia_Stock_Bovino_Salta_departamento_2012-2025.csv"], refresco=["fuentes/ganaderia/cache_gan"],
      trabajo="fuentes/ganaderia", modulos=["pandas", "xlrd"],
      nota="el nombre del archivo fija 2012-2025: con un anio nuevo cambia y hay que tocar el adaptador"),
    S("oede", "Actualizar_OEDE_Empleo_Remuneraciones_Salta.md", "actualizar_oede_empleo_remuneraciones_salta.py",
      "sitio", ["OEDE_Empleo_Salta_departamento_mensual.csv", "OEDE_Remuneraciones_Salta_departamento_mensual.csv",
                "OEDE_Salta_detalle_apertura_mensual.csv"],
      refresco=["fuentes/oede/cache_oede"], trabajo="fuentes/oede", modulos=["pandas"]),
    S("vitivinicultura", "Actualizar_INV_Vitivinicultura_Salta.md", "actualizar_inv_vitivinicultura_salta.py",
      "sitio", ["inv_salta_tidy.csv"], refresco=["fuentes/inv/cache_inv"], trabajo="fuentes/inv",
      modulos=["pandas", "pdfplumber"]),
    S("educacion_departamentos", "Actualizar_Educacion_Departamentos_Salta.md",
      "actualizar_educacion_departamentos_salta.py", "sitio", ["educacion_departamentos_salta_tidy.csv"],
      trabajo="fuentes/educacion_departamentos", modulos=["pandas", "openpyxl"],
      nota="YEARS llega a 2024 en el codigo: un anio nuevo se agrega a mano"),
    S("energia_departamento", "Actualizar_Produccion_Energia_Salta_por_Departamento.md",
      "actualizar_produccion_energia_salta_por_departamento.py", "sitio",
      ["Produccion_Petroleo_Gas_Salta_por_departamento_desde_2018.csv",
       "Produccion_Petroleo_Gas_Salta_por_departamento_anual.csv"],
      refresco=refresco_energia, trabajo="fuentes/energia", modulos=["pandas"], minutos=180,
      nota="la primera corrida baja un archivo por pozo por anio (varios GB); FALLBACK llega a 2026"),
    # Comparte el cache de energia con el anterior: va despues para no volver a bajar nada.
    S("energia_area", "Actualizar_Produccion_Energia_Salta.md", "actualizar_produccion_energia_salta.py", "otros",
      refresco=refresco_energia, trabajo="fuentes/energia", modulos=["pandas"], minutos=120),
    S("ejecucion_objeto", "Actualizar_Ejecucion_Presupuestaria_Salta.md",
      "actualizar_ejecucion_presupuestaria_salta.py", "sitio",
      ["Ejecucion_Compromisos_Objeto_Gasto_Salta_2021-2025.xlsx"], trabajo="fuentes/presupuesto_salta",
      modulos=["pandas", "pdfplumber", "requests", "openpyxl"],
      nota="cada anio nuevo se agrega a mano en URLS; el nombre del Excel cambia con el rango"),
    S("finalidad_funcion", "Actualizar_Finalidad_Funcion_Salta.md", "actualizar_finalidad_funcion_salta.py",
      "sitio", ["Ejecucion_Finalidad_Funcion_Salta_2021-2025.xlsx"], trabajo="fuentes/presupuesto_salta",
      modulos=["pandas", "pdfplumber", "requests", "openpyxl"],
      nota="cada anio nuevo se agrega a mano en URLS; el nombre del Excel cambia con el rango"),
    S("transferencias", "Actualizar_Transferencias_Salta.md", "actualizar_transferencias_salta.py", "sitio",
      ["transferencias_ff_salta_tidy.csv"], trabajo="fuentes/presupuesto_salta",
      modulos=["pandas", "pdfplumber", "requests", "openpyxl"], nota="cada anio nuevo se agrega a mano en URLS"),
    S("salud", "Actualizar_Salud_Estadisticas_Vitales_Salta.md", "actualizar_salud_estadisticas_vitales_salta.py",
      "sitio", ["Salud_Hechos_Vitales_Salta_provincia_2020-2025.csv",
                "Salud_Nacidos_Vivos_Salta_area_operativa_2021-2025.csv",
                "Salud_Servicios_Salta_provincia_2021-2025.csv", "Salud_Internacion_Salta_departamento_2025.csv"],
      modulos=["pandas", "docx", "pdfplumber"], requisito=req_salud,
      nota="las fuentes las entrega el Ministerio y se bajan a mano del Drive"),
    S("transparencia_municipal", "Actualizar_Transparencia_Municipal_RelevamientoPropio.md",
      "actualizar_transparencia_propia.py", "sitio", ["Transparencia_Municipal_Salta_RelevamientoPropio.csv"],
      requisito=req_planilla("Relevamiento_Transparencia_Municipal_Salta_planilla.csv"),
      nota="recalcula desde la planilla cargada a mano; no descarga nada"),
    S("transparencia_provincial", "Actualizar_Transparencia_Provincial_RelevamientoPropio.md",
      "actualizar_transparencia_provincial.py", "sitio", ["Transparencia_Provincial_RelevamientoPropio.csv"],
      requisito=req_planilla("Relevamiento_Transparencia_Provincial_planilla.csv"),
      nota="recalcula desde la planilla cargada a mano; no descarga nada"),
    S("gestion_municipal", "Actualizar_Gestion_Municipal_Salta.md", "actualizar_gestion_municipal_salta.py",
      "sitio", ["Gestion_Municipal_Salta_provincia_1985-2026.csv",
                "Gestion_Municipal_Salta_region_1985-2026.csv",
                "Gestion_Municipal_Salta_municipio_1985-2026.csv"],
      modulos=["pandas", "openpyxl"], requisito=req_gestion_municipal,
      nota="recalcula desde la matriz cargada a mano en fuentes/; no descarga nada. Al cambiar "
           "HASTA (anio del relevamiento) cambia el nombre de los CSV: actualizar estos tres "
           "(el tablero toma el mas reciente solo)"),
    S("habitat", "Actualizar_Habitat_Salta.md", "actualizar_habitat_salta.py", "sitio",
      ["Habitat_Salta_cloacas_censos.csv", "Habitat_Salta_EPH_hogares_3T.csv",
       "Habitat_Salta_IPV_departamento.csv"],
      modulos=["pandas", "openpyxl"],
      requisito=req_fuente("*Territorio, Ambiente y Turismo*.xlsx",
                           "la planilla del equipo TAT (Territorio, Ambiente y Turismo ... .xlsx)"),
      nota="recalcula desde la planilla del equipo TAT en fuentes/; no descarga nada"),
    S("pbg", "Actualizar_PBG_Salta.md", "actualizar_pbg_salta.py", "sitio",
      ["PBG_Salta_VAB_rama.csv"], modulos=["pandas", "openpyxl"],
      requisito=req_fuente("Cuadros_PBG_Salta*.xlsx",
                           "la transcripcion de los cuadros del PBG (Cuadros_PBG_Salta.xlsx)"),
      nota="recalcula desde la transcripcion del documento PBG en fuentes/; no descarga nada. "
           "Lista aparte las discrepancias internas conocidas del documento"),
    S("enargas_gas", "Actualizar_ENARGAS_Usuarios_Gas_Salta.md", "actualizar_enargas_usuarios_gas_salta.py",
      "sitio", ["ENARGAS_Usuarios_Gas_Salta_trimestral.csv"], refresco="flag", modulos=["pandas"],
      nota="baja GED.xlsx (~5 MB) y lee la base de su tabla dinamica"),
    S("enacom_icc", "Actualizar_ENACOM_ICC_Salta.md", "actualizar_enacom_icc_salta.py", "sitio",
      ["ENACOM_ICC_Salta_trimestral.csv", "ENACOM_ICC_Salta_departamentos.csv"],
      refresco="flag", modulos=["pandas", "numpy", "lxml"],
      semillas=["ENACOM_ICC_Salta_departamentos.csv"],
      nota="el departamental acumula trimestres: ENACOM publica solo el ultimo por localidad. "
           "Si fallan los controles no escribe nada"),
    S("oede_empresas", "Actualizar_OEDE_Empresas_Salta.md", "actualizar_oede_empresas_salta.py", "sitio",
      ["OEDE_Empresas_Salta_rama_anual.csv"], refresco="flag", modulos=["pandas", "openpyxl"]),
    S("oede_informatica", "Actualizar_OEDE_Empleo_Informatica_Salta.md",
      "actualizar_oede_empleo_informatica_salta.py", "sitio",
      ["OEDE_Empleo_Informatica_Salta_trimestral.csv"], refresco="flag", modulos=["pandas", "openpyxl"]),
    S("bcra_prestamos_agro", "Actualizar_BCRA_Prestamos_Agro_Salta.md", "actualizar_bcra_prestamos_agro_salta.py",
      "sitio", ["BCRA_Prestamos_Agro_Salta_trimestral.csv"], refresco="flag", modulos=["pandas", "openpyxl"],
      minutos=60, nota="baja vol3_ser.txt (~15 MB) y el diccionario de series del BCRA"),
    S("areas_protegidas", "Actualizar_Areas_Protegidas_Salta.md", "actualizar_areas_protegidas_salta.py",
      "sitio", ["Areas_Protegidas_Salta.csv"], refresco="flag", modulos=["pandas"],
      nota="avisa si cambia la cantidad de areas: revisar las nuevas a mano"),
    S("agricultura", "Actualizar_Agricultura_Salta.md", "actualizar_agricultura_salta.py", "sitio",
      ["CESS_Agricultura.xlsx"], refresco="flag", modulos=["openpyxl"],
      nota="conserva las campañas que la planilla tiene y la fuente todavia no publica"),
    S("empleo_minero", "Actualizar_Empleo_Minero_Salta.md", "actualizar_empleo_minero_salta.py", "sitio",
      ["Empleo_Minero_Salta_mensual.csv"], refresco="flag",
      nota="el servidor solo responde a computadoras locales, no a la nube"),
    S("bosques", "Actualizar_Bosques_MapBiomas_Salta.md", "mapbiomas_bosques_salta.py", "sitio",
      ["MapBiomas_Cobertura_Salta_provincia_1985-2025.csv"],
      opcionales=["MapBiomas_Bosques_Salta_departamento_1987-2025.csv"], modulos=["openpyxl"], minutos=60,
      nota="sin --gee-proyecto solo rehace la serie provincial; una coleccion nueva se configura a mano"),
    S("educacion_nacion", "Actualizar_Educacion_Nacion_Salta.md", "actualizar_educacion_nacion_salta.py", "otros",
      minutos=60, nota="la primera corrida baja ~180 MB a fuentes/"),
    S("exportadores_tradenet", "Actualizar_Exportadores_Salta_ArgentinaTradeNet.md",
      "actualizar_exportadores_salta.py", "opcional", refresco=["fuentes/tradenet"],
      nota="padron acumulativo: cada corrida agrega una toma con la fecha de hoy y recorre 2.663 fichas"),
]
POR_CLAVE = {e["clave"]: e for e in REGISTRO}


# ------------------------------------------------------------------- runbook contra script .py

def extraer(md_path):
    """El script de un runbook: el bloque ```python que sigue al titulo 'Script completo' (o el
    primero del archivo si no hay ese titulo) hasta su cierre. Mismo criterio que se uso para
    crear los .py."""
    lineas = io.open(md_path, encoding="utf-8-sig").read().replace("\r\n", "\n").split("\n")
    ini = next((i for i, l in enumerate(lineas) if re.match(r"^#{1,6}\s+Script completo", l, re.I)), 0)
    abre = next((i for i in range(ini, len(lineas)) if lineas[i].strip() == "```python"), None)
    if abre is None:
        return None
    cierres = [i for i in range(abre + 1, len(lineas)) if lineas[i].rstrip() == "```"]
    otras = [i for i in range(abre + 1, len(lineas)) if lineas[i].startswith("```") and lineas[i].rstrip() != "```"]
    if not cierres:
        return None
    fin = cierres[-1]
    if otras and otras[0] < fin:
        fin = max(c for c in cierres if c < otras[0])
    return "\n".join(lineas[abre + 1:fin]) + "\n"


def coherencia(e):
    md = os.path.join(AQUI, e["runbook"])
    py = os.path.join(AQUI, e["script"])
    if not os.path.exists(py):
        return "falta el .py"
    if not os.path.exists(md):
        return "falta el runbook"
    emb = extraer(md)
    src = io.open(py, encoding="utf-8-sig", newline="").read().replace("\r\n", "\n")
    return "ok" if emb == src else "el .py y el runbook difieren"


def runbooks_sin_registrar():
    import glob
    registrados = {e["runbook"] for e in REGISTRO} | {"Actualizar_Todo.md"} | set(RUNBOOKS_MANUALES)
    return sorted(os.path.basename(p) for p in glob.glob(os.path.join(AQUI, "Actualizar_*.md"))
                  if os.path.basename(p) not in registrados)


# ------------------------------------------------------------------------------- utilidades

def md5(path):
    if not os.path.exists(path):
        return None
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def borrar(p):
    if os.path.isdir(p):
        shutil.rmtree(p)
    elif os.path.exists(p):
        os.remove(p)


def apartar(rutas, ya):
    """Aparta (renombra a .anterior) lo que hay que volver a bajar. Lo ya apartado en esta corrida
    no se vuelve a tocar: dos scripts pueden compartir cache."""
    movidos = []
    for r in rutas:
        p = os.path.normpath(os.path.join(AQUI, r))
        if p in ya:
            continue
        ya.add(p)
        if not os.path.exists(p):
            continue
        borrar(p + ".anterior")
        os.replace(p, p + ".anterior")
        movidos.append(p)
    return movidos


def cerrar_apartado(movidos, ok):
    """Si el script anduvo se descarta lo viejo; si fallo, se restituye tal como estaba."""
    for p in movidos:
        viejo = p + ".anterior"
        if ok:
            borrar(viejo)
        elif os.path.exists(viejo):
            borrar(p)
            os.replace(viejo, p)


def sembrar(e):
    """Copia desde el sitio los archivos acumulativos que falten en la carpeta de scripts."""
    hechos = []
    for f in e["semillas"]:
        origen, destino = os.path.join(DATOS_SITIO, f), os.path.join(AQUI, f)
        if not os.path.exists(destino) and os.path.exists(origen):
            shutil.copy2(origen, destino)
            hechos.append(f)
    return hechos


def faltan_modulos(e, args):
    mods = list(e["modulos"])
    if e["clave"] == "bosques" and gee_proyecto(args):
        mods.append("ee")
    return [m for m in mods if importlib.util.find_spec(m) is None]


def gee_proyecto(args):
    return args.gee_proyecto or os.environ.get("CESS_GEE_PROYECTO")


def argumentos(e, args):
    a = list(e["args"])
    if e["refresco"] == "flag" and not args.sin_refrescar:
        a.append("--refrescar")
    if e["clave"] == "supermercados":
        a += ["--ipc", IPC_SITIO]
        if not (args.sin_ipc or args.sin_copiar):
            a.append("--actualizar-ipc")
    if e["clave"] == "bosques":
        a += ["--proyecto", gee_proyecto(args)] if gee_proyecto(args) else ["--solo-oficial"]
    return a


def rutas_a_apartar(e, args):
    if args.sin_refrescar or e["refresco"] in (None, "flag", "auto"):
        return []
    r = e["refresco"]
    return list(r() if callable(r) else r)


def motivo_para_no_correr(e, args):
    if not os.path.exists(os.path.join(AQUI, e["script"])):
        return "falla", "no existe %s" % e["script"]
    faltan = faltan_modulos(e, args)
    if faltan:
        return "falla", "faltan paquetes: pip install %s" % " ".join(PIP.get(m, m) for m in faltan)
    if e["requisito"]:
        r = e["requisito"]()
        if r:
            return "pendiente", r
    return None, None


def incidencias_del_log(path):
    try:
        cola = io.open(path, encoding="utf-8", errors="replace").read().splitlines()[-80:]
    except OSError:
        return ""
    texto = "\n".join(cola)
    if re.search(r"^\s*(Sin incidencias|Incidencias: ninguna)", texto, re.M | re.I):
        return "sin incidencias"
    if re.search(r"Incidencias[^\n]*:\s*\n\s*-\s*ningun", texto, re.I):
        return "sin incidencias"
    if re.search(r"incidencia", texto, re.I):
        return "con incidencias"
    return ""


def cola_del_log(path, n=6):
    """Ultimas lineas del log, sin el encabezado que agrega este script."""
    try:
        lineas = io.open(path, encoding="utf-8", errors="replace").read().rstrip().splitlines()
    except OSError:
        return []
    return [l for l in lineas[3:] if l.strip()][-n:]


def copiar_al_sitio(nombre, t0, obligatorio):
    """Copia un archivo de la carpeta de scripts al sitio si se reescribio en esta corrida."""
    origen = os.path.join(AQUI, nombre)
    destino = os.path.join(DATOS_SITIO, nombre)
    if not os.path.exists(origen) or os.path.getmtime(origen) < t0 - 2:
        return "no reescrito" if obligatorio else None
    if md5(origen) == md5(destino):
        return "sin cambios"
    tmp = destino + ".tmp"
    shutil.copy2(origen, tmp)
    os.replace(tmp, destino)
    return "actualizado"


def seleccion(args):
    if args.solo:
        desconocidas = [c for c in args.solo if c not in POR_CLAVE]
        if desconocidas:
            raise SystemExit("Claves desconocidas: %s. Ver --listar." % ", ".join(desconocidas))
        elegidas = [e for e in REGISTRO if e["clave"] in args.solo]
    else:
        grupos = {"sitio"} if args.solo_tableros else {"sitio", "otros"}
        incluir = set(args.incluir or [])
        elegidas = [e for e in REGISTRO if e["grupo"] in grupos or e["clave"] in incluir]
    for c in (args.excluir or []) + (args.incluir or []):
        if c not in POR_CLAVE:
            raise SystemExit("Clave desconocida: %s. Ver --listar." % c)
    return [e for e in elegidas if e["clave"] not in set(args.excluir or [])]


# ------------------------------------------------------------------------------------ comandos

def listar():
    print("%-25s %-9s %-7s %s" % ("clave", "grupo", "refresco", "script  ->  lo que copia al sitio"))
    for e in REGISTRO:
        r = e["refresco"]
        ref = "aparta" if isinstance(r, list) or callable(r) else (r or "-")
        print("%-25s %-9s %-8s %s" % (e["clave"], e["grupo"], ref, e["script"]))
        for f in e["al_sitio"] + e["opcionales"]:
            print("%45s-> %s" % ("", f))
        if e["nota"]:
            print("%45s(%s)" % ("", e["nota"]))
    print("\nRunbooks que no se corren a proposito:")
    for r, motivo in RUNBOOKS_MANUALES.items():
        print("  - %s: %s" % (r, motivo))
    print("\nEl sitio lee estos archivos, pero ningun script los produce (se actualizan a mano):")
    for archivos, tema in SIN_SCRIPT:
        print("  - %s  [%s]" % (archivos, tema))
    sueltos = runbooks_sin_registrar()
    if sueltos:
        print("\nRunbooks sin registrar en actualizar_todo.py (no se corren): " + ", ".join(sueltos))


def simular(args):
    print("Simulacion: no se corre ni se modifica nada.\n")
    ya = set()
    for e in seleccion(args):
        estado, motivo = motivo_para_no_correr(e, args)
        coh = coherencia(e)
        if estado:
            print("%-25s %-9s %s" % (e["clave"], estado.upper(), motivo))
        else:
            cwd = e["trabajo"] or "."
            print("%-25s %-9s python %s %s   (cwd %s)" % (e["clave"], "correria", e["script"],
                                                          " ".join(argumentos(e, args)), cwd))
            sem = [f for f in e["semillas"] if not os.path.exists(os.path.join(AQUI, f))
                   and os.path.exists(os.path.join(DATOS_SITIO, f))]
            if sem:
                print("%37s copiaria desde el sitio antes de correr: %s" % ("", ", ".join(sem)))
            ap = [p for p in rutas_a_apartar(e, args) if p not in ya]
            ya.update(ap)
            if ap:
                print("%37s apartaria para volver a bajar: %s" % ("", ", ".join(ap)))
        if coh != "ok":
            print("%37s AVISO: %s" % ("", coh))
    sueltos = runbooks_sin_registrar()
    if sueltos:
        print("\nRunbooks sin registrar (no se corren): " + ", ".join(sueltos))


def actualizar(args):
    elegidas = seleccion(args)
    marca = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    dir_logs = os.path.join(AQUI, "logs", marca)
    os.makedirs(dir_logs, exist_ok=True)
    ipc_antes = md5(IPC_SITIO)
    ya_apartado = set()
    resultados = []
    print("Actualizacion del Monitor — %d scripts — logs en %s\n" % (len(elegidas), dir_logs))

    for n, e in enumerate(elegidas, 1):
        r = dict(clave=e["clave"], estado="", detalle="", segundos=0, incidencias="", copias={},
                 coherencia=coherencia(e), log=os.path.join(dir_logs, e["clave"] + ".log"))
        resultados.append(r)
        print("[%2d/%d] %-25s " % (n, len(elegidas), e["clave"]), end="", flush=True)

        estado, motivo = motivo_para_no_correr(e, args)
        if estado:
            r["estado"], r["detalle"] = estado, motivo
            print(estado.upper() + " — " + motivo)
            continue

        cwd = os.path.join(AQUI, e["trabajo"]) if e["trabajo"] else AQUI
        os.makedirs(cwd, exist_ok=True)
        movidos = apartar(rutas_a_apartar(e, args), ya_apartado)
        sembrados = sembrar(e)
        cmd = [sys.executable, os.path.join(AQUI, e["script"])] + argumentos(e, args)
        # CESS_SITIO: los scripts que leen algo del sitio (el IPC, una serie para continuar) usan la
        # misma carpeta que este proceso.
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", CESS_SITIO=SITIO)
        t0 = time.time()
        with open(r["log"], "wb") as log:
            log.write(("$ %s\n(cwd %s)\n%s\n" % (" ".join(cmd), cwd, "".join(
                "(copiado desde el sitio antes de correr: %s)\n" % f for f in sembrados))).encode("utf-8"))
            log.flush()
            try:
                p = subprocess.run(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                                   timeout=e["minutos"] * 60)
                codigo = p.returncode
            except subprocess.TimeoutExpired:
                codigo = "timeout"
        r["segundos"] = round(time.time() - t0)
        ok = codigo == 0
        cerrar_apartado(movidos, ok)

        if ok:
            r["estado"] = "ok"
            r["incidencias"] = incidencias_del_log(r["log"])
            if not args.sin_copiar:
                for f in e["al_sitio"]:
                    r["copias"][f] = copiar_al_sitio(f, t0, True)
                for f in e["opcionales"]:
                    c = copiar_al_sitio(f, t0, False)
                    if c:
                        r["copias"][f] = c
        elif e["pendiente_si"] is not None and codigo == e["pendiente_si"]:
            r["estado"], r["detalle"] = "pendiente", " / ".join(cola_del_log(r["log"], 2))
        else:
            r["estado"] = "falla"
            r["detalle"] = ("supero %d minutos" % e["minutos"]) if codigo == "timeout" else "codigo %s" % codigo
        copias = ", ".join("%s: %s" % (k, v) for k, v in r["copias"].items() if v != "sin cambios")
        print("%s (%ds)%s%s%s" % (r["estado"].upper(), r["segundos"],
                                  " — " + r["detalle"] if r["detalle"] else "",
                                  " — " + r["incidencias"] if r["incidencias"] else "",
                                  " — " + copias if copias else ""))
        if r["coherencia"] != "ok":
            print("%36sAVISO: %s" % ("", r["coherencia"]))

    # ---- sitio: que cambio y build
    cambiados = [f for r in resultados for f, c in r["copias"].items() if c == "actualizado"]
    if md5(IPC_SITIO) != ipc_antes:
        cambiados.append("ipc_noa_mensual.csv")
    build = "no se corrio"
    if args.sin_build:
        build = "omitido (--sin-build)"
    elif cambiados or args.forzar_build:
        print("\nbuild.py ... ", end="", flush=True)
        log_b = os.path.join(dir_logs, "build.log")
        with open(log_b, "wb") as log:
            try:
                p = subprocess.run([sys.executable, "build.py"], cwd=SITIO, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"),
                                   timeout=30 * 60)
                build = "ok" if p.returncode == 0 else "FALLO (codigo %d, ver build.log)" % p.returncode
            except subprocess.TimeoutExpired:
                build = "FALLO (supero 30 minutos)"
        print(build)
    else:
        build = "no hacia falta: ningun archivo del sitio cambio"

    resumen = escribir_resumen(dir_logs, marca, resultados, cambiados, build, args)
    print("\n" + resumen)
    print("Resumen: %s" % os.path.join(dir_logs, "resumen.md"))
    return 1 if any(r["estado"] == "falla" for r in resultados) or build.startswith("FALLO") else 0


def escribir_resumen(dir_logs, marca, resultados, cambiados, build, args):
    cuenta = {}
    for r in resultados:
        cuenta[r["estado"]] = cuenta.get(r["estado"], 0) + 1
    L = ["# Actualizacion del Monitor — %s" % marca.replace("_", " "), ""]
    L.append("%d scripts: %s." % (len(resultados), ", ".join("%d %s" % (v, k) for k, v in sorted(cuenta.items()))))
    L.append("Archivos del sitio que cambiaron: %d. Build: %s." % (len(cambiados), build))
    L.append("Carpeta de scripts: `%s`. Carpeta del sitio: `%s`." % (AQUI, SITIO))
    if args.sin_copiar:
        L.append("Con --sin-copiar: el sitio no se toco.")
    L += ["", "| script | estado | seg | incidencias | al sitio |", "|---|---|---|---|---|"]
    for r in resultados:
        copias = "; ".join("%s: %s" % (k, v) for k, v in r["copias"].items()) or "—"
        L.append("| %s | %s | %s | %s | %s |" % (r["clave"], r["estado"], r["segundos"] or "",
                                                r["incidencias"] or "", copias))
    pend = [r for r in resultados if r["estado"] == "pendiente"]
    if pend:
        L += ["", "## Pendientes: necesitan una fuente que se baja a mano", ""]
        L += ["- **%s**: %s" % (r["clave"], r["detalle"]) for r in pend]
    fallas = [r for r in resultados if r["estado"] == "falla"]
    if fallas:
        L += ["", "## Fallas", ""]
        for r in fallas:
            L.append("- **%s**: %s. Log: `%s`" % (r["clave"], r["detalle"], os.path.relpath(r["log"], AQUI)))
            L += ["    > " + l for l in cola_del_log(r["log"])]
    no_reesc = [(r["clave"], f) for r in resultados for f, c in r["copias"].items() if c == "no reescrito"]
    if no_reesc:
        L += ["", "## Terminaron bien pero no reescribieron lo que el sitio lee", "",
              "Suele ser un cambio de nombre del archivo (un rango de años que se corrió) que el "
              "adaptador del sitio todavía no conoce. No se copió nada.", ""]
        L += ["- %s: `%s`" % (c, f) for c, f in no_reesc]
    avisos = [r for r in resultados if r["coherencia"] != "ok"]
    if avisos:
        L += ["", "## El .py y su runbook no coinciden", ""]
        L += ["- %s: %s" % (r["clave"], r["coherencia"]) for r in avisos]
    if cambiados:
        L += ["", "## Archivos de la carpeta datos/ del sitio que cambiaron", ""] + ["- `%s`" % f for f in cambiados]
    L += ["", "## Lo que este proceso no actualiza", "",
          "El sitio también lee estos archivos, pero ningún script de la carpeta de scripts los produce:", ""]
    L += ["- %s (%s)" % (a, t) for a, t in SIN_SCRIPT]
    sueltos = runbooks_sin_registrar()
    if sueltos:
        L += ["", "Runbooks sin registrar en `actualizar_todo.py`: " + ", ".join(sueltos)]
    texto = "\n".join(L) + "\n"
    io.open(os.path.join(dir_logs, "resumen.md"), "w", encoding="utf-8", newline="\n").write(texto)
    return texto


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--listar", action="store_true", help="muestra el registro y termina")
    ap.add_argument("--simular", action="store_true", help="revisa requisitos sin correr nada")
    ap.add_argument("--solo", nargs="+", metavar="CLAVE", help="corre solo esas claves")
    ap.add_argument("--excluir", nargs="+", metavar="CLAVE", help="saltea esas claves")
    ap.add_argument("--incluir", nargs="+", metavar="CLAVE", help="suma claves del grupo opcional")
    ap.add_argument("--solo-tableros", action="store_true", help="solo los scripts que alimentan el sitio")
    ap.add_argument("--sin-refrescar", action="store_true", help="reusa las descargas en cache")
    ap.add_argument("--sin-ipc", action="store_true", help="no refresca el IPC NOA compartido")
    ap.add_argument("--sin-copiar", action="store_true", help="no copia nada a la carpeta datos/ del sitio")
    ap.add_argument("--sin-build", action="store_true", help="no corre build.py")
    ap.add_argument("--forzar-build", action="store_true", help="corre build.py aunque nada haya cambiado")
    ap.add_argument("--gee-proyecto", help="proyecto de Earth Engine para bosques por departamento "
                                           "(o la variable CESS_GEE_PROYECTO)")
    ap.add_argument("--scripts", metavar="DIR", help="carpeta de los scripts (o la variable CESS_SCRIPTS); "
                                                     "por defecto, la de este archivo")
    ap.add_argument("--sitio", metavar="DIR", help="carpeta del sitio, la que tiene build.py (o la variable "
                                                   "CESS_SITIO); por defecto se busca sola")
    args = ap.parse_args()
    if args.listar:
        fijar_carpetas(args.scripts, args.sitio, exigir_sitio=False)
        return listar()
    fijar_carpetas(args.scripts, args.sitio)
    mostrar_carpetas()
    if args.simular:
        return simular(args)
    sys.exit(actualizar(args))


if __name__ == "__main__":
    main()
```
