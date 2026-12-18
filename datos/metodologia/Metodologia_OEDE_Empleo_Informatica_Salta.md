# Metodología — Empleo registrado en informática en Salta (OEDE)

Serie trimestral de los **asalariados registrados del sector privado** que trabajan en Salta en
**actividades de informática** (CIIU rev.3, división 72), desde el 1.er trimestre de 2015. Archivo:
`datos/OEDE_Empleo_Informatica_Salta_trimestral.csv`. Script:
`actualizar_oede_empleo_informatica_salta.py` (ver `Actualizar_OEDE_Empleo_Informatica_Salta.md`).

Completa, junto con las empresas de informática (`Metodologia_OEDE_Empresas_Salta.md`), el
indicador priorizado del CESS «Empleo y empresas en informática».

## Resultado en una línea

En el 2.º trimestre de 2026 había en Salta **446 puestos asalariados registrados en informática**.
El promedio de 2025 fue de **431 puestos**, un 4% más que en 2024 y un 38% más que en 2016 (312):
la suba se concentra entre 2019 y 2021.

## 1. Fuente

Observatorio de Empleo y Dinámica Empresarial (OEDE), Ministerio de Capital Humano, en base al
SIPA. Página «Estadísticas provinciales»:
<https://www.argentina.gob.ar/trabajo/estadisticas/oede-estadisticas-provinciales>.

Planilla `provinciales_serie_empleo_trimestral_2dig_*.xlsx` («Empleo. Asalariados registrados del
sector privado por rama de actividad - Trimestres corridos»; en la descarga del 18/12/2026, sufijo
`_8`, 1.er trim. 1996 – 2.º trim. 2026). Una hoja por provincia; filas = ramas CIIU rev.3 por letra
y a 2 dígitos; columnas = trimestres («1º Trim 1996», «2° Trim 2026»: el ordinal viene con `º` o
con `°`).

## 2. Cobertura y unidad de análisis

- **Puestos de trabajo asalariados registrados** del sector privado (incluye empresas con
  participación estatal y privada). Promedio del trimestre según el OEDE.
- **Ubicación:** el empleo se asigna a la provincia **donde las empresas declaran que trabajan las
  personas** (nota 1 de la planilla), no a la del domicilio de la empresa.
- **División 72, Actividades de informática:** consultoría en equipos y programas, desarrollo de
  software, procesamiento de datos, bases de datos, mantenimiento y reparación de equipos
  informáticos.
- No incluye cuentapropistas, monotributistas ni empleo no registrado.

## 3. Esquema del CSV

| Columna | Contenido |
|---|---|
| `anio` | Año |
| `trimestre` | 1 a 4 |
| `periodo` | `AAAA-Tn`, el mismo formato que usa el sitio |
| `codigo` | `72` |
| `rama` | Nombre de la planilla: «Actividades de informática» |
| `empleo` | Puestos; vacío si la planilla dice `s.d.` (secreto estadístico) |

UTF-8 con BOM. 46 filas en la versión del 18/12/2026 (1T 2015 – 2T 2026), sin celdas vacías.

## 4. Transformaciones aplicadas

1. Se toma la hoja «Salta» y la fila con código `72`.
2. Se interpretan los encabezados de trimestre con una expresión tolerante a `º`/`°`.
3. Se conservan los trimestres desde 2015; `s.d.` pasa a vacío.
4. En el sitio, el valor **anual** es el **promedio de los cuatro trimestres** y sólo se calcula
   para años completos (hoy, 2015–2025); 2026 se ve sólo en la vista trimestral.

## 5. Verificación

- Trimestres consecutivos, sin huecos (control del script).
- La división 72 nunca supera a su sección K (control del script).
- Contraste manual con la planilla: 1T 2015 = 340, 4T 2015 = 689, 1T 2016 = 310, 4T 2024 = 417,
  2T 2026 = 446.

Valores de control (promedios anuales): 2016 = 311,8; 2019 = 329,0; 2021 = 438,2; 2024 = 414,5;
2025 = 430,8.

## 6. En el sitio

- Tablero **Empleo registrado y remuneraciones** (`tema/empleo.html`), gráfico «Empleo registrado
  en informática» (trimestral / anual). Métrica `empleo_rama`, rubro «Informática», nivel
  provincial; la arma `empleo()` en `adapters.py`. Es una métrica aparte de `empleo` para que el
  gráfico apilado por rubro no la sume encima de «Servicios», que ya la incluye.
- **Tabla de indicadores** (portada), eje Económico-productivo, subeje Empleo y capacidades, «De
  resultados»: fila «Empleo registrado en informática», frecuencia anual (`EXTRA["empleo"]` en
  `indicadores.py`). En `priorizados.py` cubre, con «Empresas de informática», el priorizado
  «Empleo y empresas en informática».

## 7. Supuestos y limitaciones

- **Salto de 2015.** El 3.er y 4.º trimestre de 2015 (535 y 689 puestos) están muy por encima del
  resto de la serie y en el 1.er trimestre de 2016 vuelve a 310. El dato es el que publica el
  OEDE; en esos mismos trimestres también salta la división 74 (servicios a empresas), lo que
  sugiere una reclasificación o declaración transitoria de alguna firma. Por eso el promedio de
  2015 (479) no es una buena base de comparación: conviene comparar desde 2016.
- **Sólo empleo asalariado registrado.** En informática hay mucho trabajo independiente y para el
  exterior, que esta serie no capta.
- **CIIU rev.3.** No es comparable directamente con la sección J de CLANAE 2010 / CIIU rev.4.
- **Secreto estadístico.** Si en una publicación futura aparece `s.d.`, el trimestre queda vacío y
  el año no tiene promedio anual.
- **Revisiones.** El OEDE puede revisar trimestres anteriores; conviene regenerar la serie completa.
