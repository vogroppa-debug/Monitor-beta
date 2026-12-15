# Metodología — Producto Bruto Geográfico de Salta: VAB por rama

## Fuente

- **Documento:** «Producto Bruto Geográfico» de la Provincia de Salta, del CESS. Serie 2004-2023 a precios corrientes y constantes de 2004.
- **Insumo directo:** «Cuadros_PBG_Salta.xlsx», transcripción de los 105 cuadros del documento, una hoja por cuadro. Es la versión del 2026-12-07 en el Drive del CESS, bajada el 2026-12-15 a `datos-drive/fuentes/`. Método: lectura del .xlsx con openpyxl.
- **Cuadros usados:**
  - 100, 101 y 102 (págs. 159-161): VAB por rama a precios de 2004, en pesos;
  - 103 (pág. 162): participación de cada rama en el VAB total;
  - 102b (pág. 163; en el documento también numerado 102): participación de cada sector.
- **Comparación con la copia anterior.** Se comparó con la transcripción de julio de 2026 (`Indicadores/Cuadros_PGB_Salta.xlsx`), celda por celda, en los cuadros 100 a 103 y 102b. **Los valores son idénticos.** Cambia el formato:
  - la versión de julio traía todo como texto en formato latino;
  - la de diciembre trae números, salvo el Cuadro 102b;
  - «n.c.p.» pasó a «ncp»;
  - en julio el encabezado del Cuadro 103 estaba corrido una columna.

## Formato numérico detectado

| Columnas | Configuración | Criterio |
|---|---|---|
| VAB, Cuadros 100-102 | numérica del .xlsx (46 columnas «sin separadores» en el resumen del script) | celdas numéricas |
| Participación, Cuadro 103 | numérica del .xlsx (decimal con punto) | celdas numéricas |
| Participación por sector, Cuadro 102b | **latina** (`37,0`) | coma seguida de un dígito, nunca de tres: es coma decimal. Sin puntos de miles |

La versión de julio traía el VAB como `$ 1.557.943.320`: configuración latina, decidida por el agrupamiento de a tres con dos o más puntos. El script la reconoce igual: quita `$` y espacios, elimina los puntos de miles y pasa la coma a punto. La salida queda en formato inglés: punto decimal y sin separador de miles. El VAB se guarda en pesos enteros.

## Transformaciones aplicadas

- Se unen los tres tramos de años del VAB (2004-2010, 2011-2017, 2018-2023) por rama.
- Las ramas se identifican por el comienzo del nombre, sin tildes. Llevan la letra de la CIIU rev. 3 que usa el documento:

  | Letra | Rama |
  |---|---|
  | A | Agricultura, ganadería, caza y silvicultura |
  | C | Explotación de minas y canteras |
  | D | Industria manufacturera |
  | E | Electricidad, gas y agua |
  | F | Construcción |
  | G | Comercio |
  | H | Hotelería y restaurantes |
  | I | Transporte, almacenamiento y comunicaciones |
  | J | Intermediación financiera |
  | K | Servicios inmobiliarios, empresariales y de alquiler |
  | L | Administración pública y defensa |
  | M | Enseñanza |
  | N | Servicios sociales y de salud |
  | O | Servicios comunitarios, sociales y personales |
  | P | Hogares con servicio doméstico |

  No hay rama B (pesca). Son las mismas letras de `RAMAS_PBG` en `sitio-indicadores/indice_sintetico.py`.
- **Participación calculada:** VAB de la rama / suma de las 15 ramas del año × 100, con dos decimales. Es la que usa el tablero, porque es coherente con el VAB publicado. La publicada (un decimal) se conserva al lado.
- **Sectores:** primario = A + C; secundario = D + E + F; terciario = el resto, la convención del documento. VAB y participación calculada salen de las ramas. La participación publicada del Cuadro 102b se conserva aparte.

## Controles

- 15 ramas × 20 años, sin celdas vacías ni valores no positivos.
- Participación calculada vs. publicada (Cuadro 103): diferencia ≤ 0,15 p.p., que cubre el redondeo a un decimal.
- Las ramas publicadas del Cuadro 103 suman 100 ± 0,6 cada año. El cuadro trae su propia fila de suma (99,8 a 100,5).
- Los sectores del Cuadro 102b suman 100 ± 0,3. Cada sector publicado coincide con la suma de sus ramas publicadas (± 0,6 p.p.).
- El total publicado («TOTAL PGB SALTA», Cuadro 102) coincide con la suma de ramas.
- Saltos de orden de magnitud: un VAB de rama que cambia 10 veces o más de un año al siguiente se informa (firma de un separador mal leído). No hubo ninguno.

## Incidencias

Corrida del 2026-12-15: **sin incidencias de lectura**.

**Discrepancias internas del documento PBG.** Están en la publicación misma (verificado contra el documento el 2026-12-15) y en las dos transcripciones (julio y diciembre): no son errores de lectura ni de transcripción. El script las lista aparte (`CONOCIDAS`) y no las corrige. **Criterio adoptado: el total del VAB es la suma de las 15 ramas**, y las participaciones de ramas y sectores se calculan sobre ese total.

| Discrepancia | Años | Magnitud | Tratamiento |
|---|---|---|---|
| El «TOTAL PGB SALTA» publicado es menor que la suma de las 15 ramas | 2018-2023 | 6,6 a 18,8 millones de $ de 2004 (0,06 % a 0,16 %) | El tablero usa la suma de ramas como total |
| Participación del agro en el Cuadro 103 vs. la que surge del VAB | 2004, 2008, 2009 | 0,21; -0,34; -0,20 p.p. | El tablero usa la calculada |
| Sector primario del Cuadro 102b vs. A + C del Cuadro 103 | 2004, 2008, 2009 | 37,0 vs 36,3; 26,2 vs 28,0; 27,3 vs 28,4 | El tablero usa los sectores calculados desde las ramas |
| Sector terciario del Cuadro 102b vs. suma de sus ramas | 2008, 2009 | 53,7 vs 52,8; 53,6 vs 53,0 | Ídem |

Las diferencias del total (2018-2023) no se explican con ninguna rama sola. No mueven ninguna participación más allá del redondeo: las participaciones calculadas sobre la suma coinciden con el Cuadro 103 en esos años.

## Supuestos y limitaciones

- **Precios constantes de 2004.** Las participaciones del documento, y las del tablero, se calculan sobre el VAB a precios de 2004, no corrientes. Miden la estructura en volumen. Con precios relativos de 2004, el peso de ramas cuyo precio relativo cambió mucho, como minería, energía o servicios, puede diferir del que darían los precios corrientes.
- **VAB, no PBG a precios de mercado:** no incluye impuestos netos de subsidios a los productos.
- **Sin apertura por departamento:** el documento estima sólo el total provincial.
- **Última edición: 2023.** La serie se extiende sólo cuando el CESS publica una nueva edición del documento.
- La transcripción se controló por consistencia interna, no contra el PDF página por página.
