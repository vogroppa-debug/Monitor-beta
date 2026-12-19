# Metodología — Usuarios de gas natural por redes en Salta (ENARGAS)

Serie trimestral de la cantidad de **usuarios de gas natural por redes** en Salta, total y por tipo
de usuario, desde el 1.er trimestre de 2000. Archivo: `datos/ENARGAS_Usuarios_Gas_Salta_trimestral.csv`.
Script: `actualizar_enargas_usuarios_gas_salta.py` (ver `Actualizar_ENARGAS_Usuarios_Gas_Salta.md`).

Cubre el indicador priorizado del CESS «Usuarios de gas natural por redes».

## Resultado en una línea

A fin de 2025 había en Salta **196.542 usuarios** de gas natural por redes (190.763 domiciliarios,
el 97%), más del doble que a fin de 2000 (92.406). La red creció a razón de unos 5.000 usuarios
por año hasta 2020 y desde entonces a unos 1.400 por año. Último trimestre cerrado: 3T 2026, 197.307.

## 1. Fuente

Ente Nacional Regulador del Gas (ENARGAS), «Datos operativos» de las licenciatarias de distribución:
<https://www.enargas.gob.ar/secciones/transporte-y-distribucion/datos-operativos.php>, archivo
**Gas Entregado** (`GED.xlsx`). Sus cuadros 1.04 a 1.11 («Gas entregado y nro. de usuarios, por
distribuidora / subzona / provincia y tipo de servicio o de usuario») son tablas dinámicas de
Excel. La base completa —mes, provincia, distribuidora, tipo de usuario, variable (`NroClientes`
o `Volumen`) y cantidad, desde enero de 1993— está en la **caché de la tabla dinámica**
(`xl/pivotCache/pivotCacheDefinition*.xml` y `pivotCacheRecords*.xml`), que el script lee
directamente del `.xlsx`. En la descarga del 19/12/2026 llega a octubre de 2026.

El mismo conjunto figura en datos.gob.ar como «Datos Operativos de Gas Natural» (ENARGAS).

## 2. Cobertura y unidad de análisis

- **Usuarios = «Número de usuarios - En condiciones de ser facturados»** (variable `NroClientes`).
  Es un stock: cuántos usuarios hay en el mes.
- **Distribuidora:** en Salta todos los usuarios son de Gasnor (distribuidora «Noroeste» en la base).
- **Tipos de usuario** (`TipoDeCliente`): domiciliarios, comerciales, industriales, entes oficiales,
  GNC (estaciones de servicio), centrales eléctricas. La base tiene además «SDB»
  (subdistribuidoras), que hoy no aparece en Salta; el script lo toma si aparece.
- **Nivel:** provincial. La fuente no abre por departamento.

## 3. Esquema del CSV

| Columna | Contenido |
|---|---|
| `anio` | Año |
| `trimestre` | 1 a 4 |
| `periodo` | `AAAA-Tn`, el formato del sitio |
| `mes_cierre` | Mes del dato: 3, 6, 9 o 12 |
| `tipo_usuario` | Domiciliarios, Comerciales, Industriales, Entes oficiales, GNC, Centrales eléctricas, Total |
| `usuarios` | Cantidad de usuarios en el mes de cierre |

UTF-8 con BOM. Versión del 19/12/2026: 107 trimestres (1T 2000 – 3T 2026) × 7 filas = 749 filas.

## 4. Transformaciones aplicadas

1. Se toman los registros con `Provincia = Salta` y `Variable = NroClientes` y se suman por mes y
   tipo de usuario (en Salta hay un solo registro por mes y tipo).
2. **Trimestre = dato del último mes del trimestre** (marzo, junio, septiembre, diciembre). Como
   es un stock, no se suman ni promedian los meses. Sólo trimestres cerrados: octubre de 2026 no
   entra hasta que se publique diciembre.
3. `Total` = suma de los tipos.
4. En el sitio, el **dato anual es el de diciembre** (= 4.º trimestre); sólo años cerrados.

## 5. Verificación

- Meses consecutivos sin huecos desde enero de 1993; total = suma de tipos (controles del script).
- Contraste con el cuadro 1.06 del archivo: diciembre de 2000 = 92.406; diciembre de 2015 =
  168.545; diciembre de 2025 = 196.542; septiembre de 2026 = 197.307.

## 6. En el sitio

- Tablero **Gas natural por redes** (`tema/gas-natural.html`, área Energía): «Usuarios de gas
  natural por redes» (total) y «Usuarios por tipo», ambos con selector trimestral / anual. Los
  arma `gas_natural()` en `adapters.py` (métrica `usuarios_gas`).
- **Tabla de indicadores** (portada), eje Económico-productivo, subeje Infraestructura y
  logística, **de oferta o proceso**: «Usuarios de gas natural por redes», dato anual (diciembre).
  En `priorizados.py` cubre el priorizado «Usuarios de gas natural por redes».

## 7. Supuestos y limitaciones

- **Usuarios, no hogares.** No es la cobertura de la red sobre la población: para el porcentaje
  de hogares con gas de red hay que usar el Censo. Un edificio con medidor central puede ser un
  solo usuario.
- **Reclasificaciones entre tipos.** En el 1T 2002 los comerciales pasan de 1.461 a 2.100, los
  industriales de 488 a 677 y los entes oficiales de 774 a 481, sin cambio en el total; en el 4T
  2008 los industriales pasan de 710 a 1.011 y los comerciales de 2.791 a 2.994. Son cambios de
  clasificación de la distribuidora, no altas reales: comparar tipos a través de esas fechas con
  cuidado. El total no tiene saltos.
- **Revisiones.** ENARGAS puede corregir meses anteriores; conviene regenerar la serie completa.
