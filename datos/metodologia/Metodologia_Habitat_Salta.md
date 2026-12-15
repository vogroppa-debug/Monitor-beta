# Metodología — Hábitat e infraestructura básica (Salta): cloacas e IPV

## Fuente

- **Insumo directo:** planilla «Territorio, Ambiente y Turismo Iris.xlsx», versión 6 del Monitor TAT. La armó el equipo de Territorio, Ambiente y Turismo; está en el Drive compartido del CESS (carpeta del área TAT). Se bajó el 2026-12-15 a `datos-drive/fuentes/`. Método: lectura del .xlsx con openpyxl, sin descargas web.
- **Fuentes primarias que transcribe la planilla:**
  - **Cloacas por departamento, censos 2010 y 2022:** INDEC, CNPV 2010 (cuadro H2-D departamental) y CNPV 2022. Es el porcentaje de hogares cuyo inodoro desagua a red pública, sobre el total de hogares. Total provincial: 2010, 186.151 de 299.794 hogares; 2022, 289.781 de 418.430.
  - **Serie anual urbana:** DGE Salta, Anuario 2025, cuadro 3.4.2.1 (EPH, Salta Total Urbano, 3.er trimestre). Toma los hogares que acceden a desagüe a red pública y a agua de red, y los hogares con más de tres personas por cuarto.
  - **IPV:** DGE Salta, Anuario 2025, cuadro 3.4.1 (viviendas y soluciones habitacionales del Instituto Provincial de Vivienda por departamento, 2017-2025). 2025 está contrastado con el cuadro 3.4.1.1 en la planilla.

## Formato numérico detectado

| Columna | Configuración | Criterio |
|---|---|---|
| Porcentajes de cloacas (hoja 06) | numérica del .xlsx (decimal con punto) | celdas numéricas: no hay texto que interpretar |
| Hogares y porcentajes EPH (hoja 22) | numérica del .xlsx | ídem |
| Viviendas y soluciones IPV (hojas 18 y 20) | numérica del .xlsx; vacías donde la fuente tiene guion | ídem |

El script trata igual las celdas de texto, si aparecen en una versión futura. Decide la configuración de cada columna completa con la regla del último separador y el agrupamiento de a tres. Si una columna mezcla configuraciones, avisa. Un valor que no se puede leer se informa como incidencia, nunca se descarta en silencio. Los CSV de salida usan formato inglés (punto decimal, sin separador de miles) y UTF-8 con BOM.

## Transformaciones aplicadas

- Las tablas se ubican por el texto de su encabezado y no por número de fila. Los años se toman del encabezado.
- **Cloacas.** Se pasan a formato largo: un registro por año y territorio. Las regiones son las que publica la planilla, que agrupa departamentos completos con el criterio de J. Paz, igual que los tableros del PDES del sitio: Puna = Los Andes y Yungas = Orán. No se recalculan, porque la planilla no trae los conteos departamentales.
- **EPH.** Los porcentajes se recalculan como hogares con el servicio sobre el total de hogares expandidos. En 2024 la planilla trae el porcentaje publicado con un decimal (88,2) y el recálculo da 88,16. La variable «saneamiento adecuado» no se incluye: la fuente advierte que es otra variable y que no surge de sumar agua y cloacas.
- **IPV.**
  - «Varios», las intervenciones sin departamento asignado, pasa a llamarse «Sin asignar».
  - El guion de la fuente queda como celda vacía: es dato ausente o nulo según el cuadro, no un cero comprobado. Para controlar la suma se lo trata como cero, como hace la propia planilla.

## Controles

- Cloacas:
  - 23 departamentos y las 8 regiones del PDES;
  - cada departamento tiene una región conocida;
  - porcentajes entre 0 y 100;
  - el % provincial coincide con el cociente de los conteos citados en la nota de la hoja (tolerancia 0,01 p.p.).
- IPV:
  - por año, 23 departamentos más «Sin asignar», sin repetidos;
  - la región de cada departamento coincide con la de la hoja de cloacas;
  - la suma de departamentos coincide con el total provincial de la hoja 18, para viviendas y soluciones.
- EPH: el porcentaje recalculado difiere del publicado en menos de 0,06 p.p.
- Saltos de orden de magnitud: un valor provincial del IPV que se aparta 10 veces o más de la mediana de su serie se informa como incidencia, salvo que esté en la lista `VERIFICADOS` del script.

## Incidencias

Corrida del 2026-12-15: **sin incidencias**.

Valores extremos verificados como reales:

| Serie | Año | Valor | Mediana 2017-2025 | Resolución |
|---|---|---|---|---|
| Viviendas IPV | 2024 | 48 | 703 | Dato del cuadro 3.4.1 (y de la hoja 18). Es el piso de la serie, no un error de lectura. 2025 (315) rebota a +556 % interanual. |
| Soluciones IPV | 2024 | 10 | 452 | Ídem. |

## Supuestos y limitaciones

- **Censo y EPH no se comparan.** El censo cubre todos los hogares de la provincia, urbanos y rurales: 69,3 % con cloaca en 2022. La EPH cubre sólo los aglomerados urbanos (Salta Total Urbano): 86,2 % en 2022. La diferencia es de cobertura, no de tendencia. El tablero las muestra por separado.
- **Regiones aproximadas.** Siete departamentos se reparten entre dos regiones del PDES. Acá van enteros a una sola (criterio Paz): las cifras regionales pueden diferir de las del informe de regionalización, que reparte esos departamentos.
- **Vivienda no es solución habitacional.** Las viviendas son unidades completas; las soluciones son ampliaciones, mejoras o modificaciones de una vivienda existente. No se suman como viviendas: la suma mide «intervenciones».
- **«Entregadas o terminadas».** El cuadro 3.4.1 registra viviendas atendidas por operatoria según el Área Obras del IPV. No distingue entrega de terminación ni incluye operatorias municipales o nacionales sin intervención del IPV.
- La planilla es una transcripción. Los valores no se cotejaron de nuevo contra los cuadros del INDEC y de la DGE.
