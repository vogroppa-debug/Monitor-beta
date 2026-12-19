# Metodología — Empresas con empleo registrado en Salta, por rama (OEDE)

Serie anual de la cantidad de empresas privadas con empleo asalariado registrado en Salta para tres
ramas de actividad: **industria manufacturera** (sección D), **comercio** (sección G) e
**informática** (división 72), desde 2015. Archivo: `datos/OEDE_Empresas_Salta_rama_anual.csv`.
Script: `actualizar_oede_empresas_salta.py` (ver `Actualizar_OEDE_Empresas_Salta.md`).

## Resultado en una línea

En 2024 había en Salta **706 empresas industriales, 3.021 comerciales y 65 de informática** con al
menos un asalariado registrado. Contra 2015, industria y comercio tienen un 4% y un 5% menos de
empresas, con el piso en 2020; informática creció un 67% (de 39 a 65), casi todo desde 2021.

## 1. Fuente

- **Organismo:** Observatorio de Empleo y Dinámica Empresarial (OEDE), Dirección Nacional de
  Estudios y Estadísticas Laborales, Ministerio de Capital Humano (antes STEySS / MTEySS).
- **Página:** «Estadísticas provinciales»,
  <https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales>.
- **Archivo:** `provinciales_serie_empresas1_*.xlsx`, «Empresas del sector privado por rama de
  actividad – Activas en cada año». Una hoja por jurisdicción; se usa la hoja **Salta**.
  El sufijo del nombre cambia entre publicaciones (hoy `_2`); el script busca el link en la página.
- **Registro de origen:** Sistema Integrado Previsional Argentino (SIPA): declaraciones juradas
  mensuales de las empresas sobre su personal en relación de dependencia.
- **Versión usada:** descarga del 18/12/2026; serie 1996–2024.

La página publica otros dos archivos de empresas (`provinciales_serie_empresas2_*` y
`…empresas3_*`). No se usan acá: lo pedido es el stock de empresas activas por rama.

## 2. Cobertura y unidad de análisis

Definiciones tomadas de la hoja «Metodología» de la propia planilla:

- **Empresa:** *«unidad legal independiente»*, identificada por su CUIT. Puede ser una persona física
  o jurídica y, en algunos casos, un grupo de plantas bajo un mismo control.
- **Sector privado:** se excluyen el sector público, el servicio doméstico, los asalariados no
  registrados y los trabajadores por cuenta propia, patrones y trabajo familiar. Las firmas con
  participación accionaria privada y estatal cuentan como privadas.
- **Rama:** la actividad **principal** de la empresa, en **CIIU revisión 3**. Sale del padrón de AFIP
  y el OEDE la corrige con la Encuesta de Indicadores Laborales, guías de empresas y cámaras.
- **Asignación provincial:** *«las empresas que informan sobre sus trabajadores en diferentes
  provincias se contabilizan en cada una de las provincias donde declararon ocupados»*. Una cadena
  con sucursales en Salta y en otras provincias suma una empresa en Salta. **Por eso la suma de las
  provincias supera el total del país**, y por eso no hay que sumar estas cifras entre provincias.
- **Activas en cada año:** empresas que declararon empleo en el año. La nota metodológica no
  detalla el criterio anual exacto (por ejemplo, cuántos meses con empleo hacen falta).

### Qué incluye cada código (CIIU rev.3)

| Código | Nivel | Nombre en la planilla | En el sitio |
|---|---|---|---|
| D | Sección | INDUSTRIA MANUFACTURERA (divisiones 15 a 37) | Industria manufacturera |
| G | Sección | COMERCIO AL POR MAYOR Y AL POR MENOR (divisiones 50, 51 y 52) | Comercio |
| 72 | División | Actividades de informática (dentro de la sección K) | Informática |

La división 72 incluye consultoría en informática, desarrollo y edición de software, procesamiento
de datos, bases de datos y mantenimiento de equipos de informática.

## 3. Esquema del CSV

```
anio,codigo,nivel,rama,rama_corta,empresas
2024,D,letra,INDUSTRIA MANUFACTURERA,Industria,706
2024,G,letra,COMERCIO AL POR MAYOR Y AL POR MENOR,Comercio,3021
2024,72,2dig,Actividades de informática,Informática,65
```

| Columna | Contenido |
|---|---|
| `anio` | Año (2015 → último publicado). |
| `codigo` | Código CIIU rev.3: `D`, `G` o `72`. |
| `nivel` | `letra` (sección) o `2dig` (división). |
| `rama` | Nombre tal como figura en la planilla. |
| `rama_corta` | Nombre corto: Industria, Comercio, Informática. |
| `empresas` | Cantidad de empresas. Vacío si la planilla dice `s.d.` (secreto estadístico). |

Codificación UTF-8 con BOM, separador coma: el mismo formato que los demás CSV del OEDE en `datos/`.

## 4. Transformaciones aplicadas

1. Se busca la fila de años (la que tiene más celdas con un año de cuatro dígitos; hoy es la fila 4
   de Excel) en lugar de fijarla, por si la planilla agrega filas de encabezado.
2. Se recorren las filas de rama y se normaliza el código: `72.0` → `72`.
3. Se toman `D`, `G` y `72` y los años ≥ 2015. Los valores se copian sin cambios; `s.d.` → vacío.

No hay agregaciones, deflactores ni estimaciones: el CSV es un recorte de la planilla.

## 5. Verificación

- **Contra la planilla:** los 30 valores (3 ramas × 10 años) se compararon con la hoja Salta y
  coinciden.
- **Comercio = suma de divisiones:** G = 50 + 51 + 52 en los diez años.
- **Industria ≈ suma de divisiones:** la suma de las divisiones 15–37 queda entre 5 y 11 empresas
  por debajo de D en todos los años, porque algunas divisiones chicas figuran como `s.d.`. Se usa el
  total de la sección, que es el dato publicado.
- **Informática:** no tiene `s.d.` desde 2015 (sí en 2013).

### Valores de control

| Año | Industria (D) | Comercio (G) | Informática (72) |
|---|---|---|---|
| 2015 | 732 | 3.185 | 39 |
| 2019 | 691 | 2.884 | 39 |
| 2020 | 642 | 2.766 | 45 |
| 2024 | 706 | 3.021 | 65 |

## 6. En el sitio

Tablero **Empleo registrado y remuneraciones** (`tema/empleo.html`), gráfico «Empresas por rama de
actividad»: métrica `empresas`, grano anual, nivel provincial. Lo arma `empleo()` en `adapters.py`,
que lee el CSV y traduce el código al nombre de rubro del tablero (`_EMPRESAS_RUBRO`). Industria y
comercio usan el mismo nombre que el empleo por rubro.

**Tabla de indicadores** (portada), eje Económico-productivo, subeje Empleo y capacidades, como
indicadores **de oferta o proceso**: «Empresas industriales», «Empresas comerciales» y «Empresas de
informática», frecuencia anual, con enlace a este gráfico (`EXTRA["empleo"]` en `indicadores.py`).
En `priorizados.py` cubren los priorizados del CESS «Empresas industriales y comerciales» y, junto
con «Empleo registrado en informática» (`Metodologia_OEDE_Empleo_Informatica_Salta.md`), «Empleo y
empresas en informática».

## 7. Supuestos y limitaciones

- **No es un censo de locales.** Cuenta empresas (CUIT) con empleo en Salta, no establecimientos.
- **Doble conteo entre provincias** (sección 2): sirve para seguir la evolución en Salta, no para
  sumar con otras provincias ni para calcular participaciones sobre el total del país.
- **Sólo empleadores registrados.** No entran cuentapropistas, monotributistas sin empleados ni
  empresas informales. En informática, donde hay mucho trabajo independiente, la serie subestima
  la actividad del sector.
- **CIIU rev.3.** El OEDE sigue publicando en rev.3; no es comparable directamente con series en
  CLANAE 2010 / CIIU rev.4 (por ejemplo, la división 72 no coincide con la sección J de rev.4).
- **Revisiones.** El OEDE puede revisar años anteriores en cada publicación (por declaraciones
  tardías). Conviene regenerar la serie completa, no sólo agregar el último año.
