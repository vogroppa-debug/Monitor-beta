# Metodología del build — Monitor de Indicadores CESS

Generado por `build.py`. Convierte los CSV tidy de los indicadores en JSON para el sitio.

## Formato numérico
Los CSV de origen (`Actualizar_*` / scripts) ya están en **formato inglés** (decimal `.`, sin separador de miles), UTF-8-sig. El build los lee como numéricos y **no** aplica conversión de separadores. Se verifica ausencia de saltos de orden de magnitud espurios por métrica.

## Transformaciones por tema
- **educacion**: normalización de nombres de departamento a Title Case con acentos; se excluyen `Enmascarado`/`Sin datos` de los rankings por departamento.
- **vitivinicultura**: sin transformación de valores (ya tidy).
- **produccion-energia**: `melt` de las 10 medidas físicas a `metrica`/`valor`; se descartan `iny_gas`, `iny_co2`, `vida_util` (todos 0 en Salta). La serie temporal se agrega por **trimestre** (suma de meses, por tipo de recurso); el ranking usa el total anual oficial.
- **empleo**: empleo por rubro/departamento y remuneración real, agregados por **trimestre** y por **año** (media de los meses del período). La remuneración es un **índice de salario real** deflactado por el **IPC NOA** (serie `145.3_INGNOANOA_DICI_M_10` de datos.gob.ar, base dic-2016), rebasado a **dic-2023 = 100** por serie; la provincial es media ponderada por empleo (Σ empleo·salario / Σ empleo). Se incluyen períodos parciales (2025); el KPI compara el último trimestre completo contra el mismo trimestre del año anterior.

## Números de ficha de la tabla de indicadores
Los códigos `I.1`…`V.4` de la Tabla de indicadores son los de las **notas técnicas de indicadores económico-productivos**, generadas desde `../notas-tecnicas-fuente/fichas.js`. Ese archivo vive **fuera del repo**, así que el código se carga a mano en el spec del indicador (`catalog.py`, y `EXTRA` en `indicadores.py`) y `qc_fichas()` lo verifica en cada build: aborta ante un código repetido o con el romano cambiado, y avisa acá abajo de los huecos. El número **ordena** la tabla dentro de cada subeje. En el eje sociocultural los códigos `I.1`…`IV.10` son los de las **Notas técnicas integradas de indicadores sociales** (Dimensiones I a IV, PDF en la carpeta de Drive de los xlsx); la numeración es propia de cada eje, así que el control de duplicados es por eje. Turismo, ambiente y los tableros sociales previos (educación por departamento, salud) no tienen ficha y muestran «—».

## Fuentes externas materializadas
- `ipc_noa_mensual.csv` — IPC Nivel General región NOA (INDEC), vía `https://apis.datos.gob.ar/series/api/series?ids=145.3_INGNOANOA_DICI_M_10&format=csv`. Refrescar volviendo a descargar ese CSV.
- **Base de los pesos constantes: octubre de 2026** (último mes publicado de ese CSV). No es un año fijo: se recalcula en cada build, es la misma para todos los tableros y se mueve sola cuando se actualiza el IPC. Las variaciones porcentuales no dependen de la base; los niveles en pesos, sí. El índice de salario real (base dic-2023 = 100) y la inversión en I+D (pesos de 2017, ya deflactada por la fuente) NO usan esta base.

## Incidencias detectadas
### produccion-energia
- produccion_energia: se descartan iny_gas, iny_co2 y vida_util (todos 0 en Salta).
- produccion_energia: serie temporal agregada por TRIMESTRE (suma de meses); el ranking y los KPIs usan el total anual oficial.
- prod_gas: 32 valor(es) a >1000× de la mediana (mediana=432.893); revisar posible artefacto de parseo.
### empleo
- empleo: remuneración expresada como ÍNDICE REAL (deflactado por IPC NOA, serie 145.3_INGNOANOA_DICI_M_10 de datos.gob.ar), base dic-2023 = 100 por serie.
- empleo: agregación TRIMESTRAL y ANUAL (media de los meses del período para empleo e índice real). Se incluyen períodos parciales (p. ej. 2025); el KPI compara el último trimestre completo contra el mismo trimestre del año anterior.
- empleo: la remuneración real provincial es media ponderada por empleo (Σ empleo·salario / Σ empleo); no se suman promedios entre rubros ni departamentos.
- empleo: empresas = firmas privadas con empleo asalariado registrado activas en el año (OEDE, CIIU rev.3: D industria, G comercio, 72 informática), sólo provincial y anual. Una firma con personal en varias provincias se cuenta en cada una.
- empleo: empleo_rama = asalariados registrados del sector privado en informática (OEDE, CIIU rev.3 división 72), trimestral y anual (promedio de los 4 trimestres, sólo años completos); asignado a la provincia donde trabajan las personas.
### turismo
- turismo: consolidado provincial de Salta (Ciudad de Salta + Cafayate) a partir de la EOH-INDEC; conteos sumados entre localidades y tasas (ocupación, estadía) recalculadas.
- turismo: agregación trimestral/anual por suma de los meses (conteos); la EOH termina en noviembre de 2025 (serie discontinuada).
- turismo: 2019-2020 sumados el 22-12-2026 (datos/metodologia/Actualizar_Turismo_EOH_2019_2020.md): oferta de los cuadros del INDEC (dic-2019 y dic-2020) y viajeros y pernoctaciones de datos.gob.ar, que coinciden entre sí y con 2021-2025. Abril y mayo de 2020 no hubo encuesta (hoteles cerrados): conteos en 0 y sin ocupación. De junio a diciembre de 2020 el INDEC no publica residentes / no residentes: esos períodos no muestran la apertura.
- viajeros: 1 valor(es) a >1000× de la mediana (mediana=44773); revisar posible artefacto de parseo.
- pernoctaciones: 2 valor(es) a >1000× de la mediana (mediana=89271); revisar posible artefacto de parseo.
### agricultura
- agricultura: campañas 2018/19–2025/26 (MAGyP); el año indica el inicio de campaña.
- agricultura: 'Salta' es el total provincial (suma de departamentos); el rendimiento provincial se calcula como producción/superficie cosechada, no como promedio simple.
### gobierno
- gobierno: ejecución del gasto provincial (consolidado Adm. Central + Organismos Descentralizados), acumulada a diciembre; fuente presupuesto.salta.gob.ar.
- gobierno: 'objeto' usa los compromisos ejecutados; el gasto es un flujo ANUAL, así que se deflacta por el IPC NOA promedio del año y se expresa en pesos de octubre de 2026 (la base es el último mes publicado del IPC y se mueve con él).
- gobierno: gasto en personal e inversión real directa sobre gasto primario, y recursos tributarios de origen provincial sobre ingresos totales, del Esquema AIF de la DNAP (APNF, 2015–2025; 2024–2025 provisorios). NOA = suma de las seis provincias.
- gasto_corr: 4 valor(es) a >1000× de la mediana (mediana=5.62828e+10); revisar posible artefacto de parseo.
- gasto_real: 4 valor(es) a >1000× de la mediana (mediana=3.13055e+11); revisar posible artefacto de parseo.
### resultado-fiscal
- resultado-fiscal: Esquema Ahorro-Inversión-Financiamiento (ejecución consolidada Adm. Central + Organismos Descentralizados, devengado), fuente presupuesto.salta.gob.ar. Resultado financiero = ingresos totales − gastos totales (VIII = XI en Salta).
- resultado-fiscal: el resultado primario es un cálculo propio (resultado financiero + intereses de la deuda), la fuente no publica una línea primaria. Los reales se deflactan por el IPC NOA del mes y quedan en pesos de octubre de 2026; la base es el último mes publicado del IPC y se mueve con él.
- resultado-fiscal: en la vista ACUMULADA el total enero-mes se deflacta por el índice del mes de cierre, no mes a mes. Sirve para comparar el mismo mes entre años, que es para lo que está el acumulado, pero no para comparar meses dentro de un año.
- resultado-fiscal: `pct_gprim` expresa el resultado financiero y el primario como % del GASTO PRIMARIO (gastos totales − intereses de la deuda). Es la medida de esfuerzo fiscal que no depende de la inflación ni del tamaño nominal del presupuesto. Al ser un cociente entre dos flujos del mismo período da idéntico en pesos corrientes y constantes, así que no se duplica por moneda. En el acumulado los meses NO son comparables entre sí (enero arranca alto y el ratio baja al avanzar el año): la comparación válida es contra el mismo mes del año anterior.
- resultado-fiscal: el informe de diciembre es el cierre anual y reexpresa el resultado del año (el flujo mensual de diciembre incorpora ajustes de cierre); 2024-12 no fue publicado.
- monto_real: 2 valor(es) a >1000× de la mediana (mediana=3.31103e+11); revisar posible artefacto de parseo.
### recaudacion
- recaudacion: Impuesto a las Actividades Económicas (Ingresos Brutos), régimen CONVENIO MULTILATERAL únicamente (no incluye contribuyentes locales/directos); por sector de actividad (CIIU). Fuente: DGR / Ministerio de Economía de Salta.
- recaudacion: mensual desde 2021, sumada por trimestre/año; cada mes se deflacta con el IPC NOA de ese mes y queda en pesos de octubre de 2026 (la base es el último mes publicado del IPC y se mueve con él). No se emite el último período incompleto.
- recaud_corr: 69 valor(es) a >1000× de la mediana (mediana=2.86524e+08); revisar posible artefacto de parseo.
- recaud_real: 65 valor(es) a >1000× de la mediana (mediana=1.18727e+09); revisar posible artefacto de parseo.
### ganaderia
- ganaderia: existencias bovinas al 31/12 de cada año (MAGyP), 2012–2025; 'Salta' es el total provincial (suma de departamentos).
- stock_bovino: 30 valor(es) a >1000× de la mediana (mediana=1993); revisar posible artefacto de parseo.
### pbg
- PBG: Valor Agregado Bruto de Salta por rama de actividad a precios de 2004, según el documento «Producto Bruto Geográfico» del CESS (Cuadros 100 a 103 y 102b), 2004-2023. Metodología en `datos/metodologia/Metodologia_PBG_Salta.md`.
- PBG: las participaciones se calculan sobre el VAB a precios de 2004 (volumen), como en el documento; con precios corrientes los pesos de las ramas serían otros.
- PBG: el total es la suma de las 15 ramas. El documento publica en 2018-2023 un total algo menor (hasta 0,16 %), y en 2004, 2008 y 2009 participaciones del agro y de los sectores que no cierran con el VAB por rama: el sitio usa las calculadas.
- PBG: sectores primario (agro y minas), secundario (industria, electricidad, gas y agua, construcción) y terciario (servicios y comercio). No hay apertura por departamento.
### mineria
- mineria: el empleo minero es de Salta (registro mensual desde 2007, media de meses por trimestre/año). La recaudación tributaria es NACIONAL del sector (por empresa, 2019–2023), no atribuible a Salta; el total en USD se recalcula como suma de impuestos.
- mineria: producción física declarada al canon minero (Secretaría de Minería y Energía de Salta, datos abiertos), una métrica por unidad; celdas vacías = no declarado, sin fila. Exportaciones mineras en millones US$ FOB corrientes, sólo años completos; provisorias: 2024, 2025.
- recaud_ars: 26 valor(es) a >1000× de la mediana (mediana=297); revisar posible artefacto de parseo.
- recaud_usd: 17 valor(es) a >1000× de la mediana (mediana=2.909); revisar posible artefacto de parseo.
- prod_tn: 1 valor(es) a >1000× de la mediana (mediana=18016); revisar posible artefacto de parseo.
### financiero
- financiero: préstamos y depósitos al sector privado (BCRA, stock a fin de trimestre, miles de $); 'Salta' es el total provincial. Los reales se deflactan por el IPC NOA del ÚLTIMO MES DEL TRIMESTRE, porque el dato es un stock a esa fecha, y quedan en pesos de octubre de 2026; la base es el último mes publicado del IPC y se mueve con él. El dato anual promedia los trimestres ya deflactados.
- financiero: inclusión financiera = cajeros, sucursales y terminales de autoservicio cada 10.000 adultos (promedio anual); cobertura desde 2019. Quedan fuera los agentes (ACSF) porque el BCRA cambió su conteo en 2025-11 y la serie con agentes no es comparable. 'Salta' se calcula sobre los adultos implícitos de los departamentos (puntos / tasa), porque el BCRA no publica la tasa provincial.
- agro_corr: 40 valor(es) a >1000× de la mediana (mediana=1.7913e+08); revisar posible artefacto de parseo.
- agro_real: 24 valor(es) a >1000× de la mediana (mediana=1.08922e+11); revisar posible artefacto de parseo.
- agro_corr tiene 504 período(s) sin su par agro_real (el IPC no llega a ese período); en modo Constantes no se dibujan.
- monto_corr tiene 108 período(s) sin su par monto_real (el IPC no llega a ese período); en modo Constantes no se dibujan.
### conectividad
- conectividad: ENACOM, accesos a internet fijo por provincia (trimestral desde 2015). La penetración por hogares se recalculó con proyecciones del Censo 2022, lo que baja los valores desde 2022; el salto de accesos de Salta entre 2025-T4 y 2026-T1 responde a cambios en la fuente.
- conectividad: la apertura por departamento parte de la tabla de ENACOM por localidad, que solo publica el último trimestre (serie desde 2026-T2, se acumula en cada actualización); la tasa usa hogares del Censo 2022 (no comparable estrictamente con la provincial de ENACOM).
### conectividad-icc
- conectividad-icc: índice compuesto de conectividad = 0,5 × subíndice de velocidad + 0,5 × subíndice de tecnología, ambos de 0 a 100, con accesos a internet fijo de ENACOM. Serie provincial 2014-T1 a 2026-T2 (ICC 78,32 en el último trimestre).
- conectividad-icc: por departamento, desde la tabla de ENACOM por localidad (sólo el último trimestre; se acumula en cada actualización), con el satelital en 0,45. En la serie provincial ENACOM lo suma a «otros» (peso 0): en 2026-T2 el subíndice de tecnología da 78,0 desde localidades y 71,0 en la serie provincial.
- conectividad-icc: ENACOM publica para 2024-T3 los mismos accesos por velocidad que en 2023-T4 (el subíndice de velocidad baja ese trimestre), y en 2024-T4 los rangos de velocidad cambian de golpe (de 61 a 78 puntos).
### construccion
- construccion: permisos de edificación privada informados a INDEC por 5 municipios de Salta (mensual); los flujos se SUMAN por trimestre/año. La superficie es intención de construir, no obra ejecutada; 'Salta' suma los municipios.
- construccion: 2019-2020 — portal de datos abiertos de Salta (DGE y Censo): total provincial anual de los 5 municipios (`Salta_permisos_edificacion_DGE_destino_anual_2014_2025.csv`, suma de destinos) y Ciudad de Salta trimestral (`Salta_permisos_construccion_DGE_ciudad_trimestral_2014_2025.csv`, obras nuevas más ampliaciones). Coinciden con el INDEC en 2022 y 2024 (±1 %). Los otros 4 municipios no tienen dato esos años; el total provincial no abre por trimestre. No se usa el portal para 2021: su total de ese año cubre sólo la Ciudad de Salta.
### recursos-municipios
- recursos-municipios: transferencias a municipios de Salta (Contaduría Gral.), mensual desde 2021, sumadas por trimestre/año. Cada MES se deflacta con el IPC NOA de ese mes antes de sumar, y el resultado queda en pesos de octubre de 2026; la base es el último mes publicado del IPC y se mueve con él. Grupos: Coparticipación, Regalías, Canon, Fondo compensador, Otros.
- monto_corr: 278 valor(es) a >1000× de la mediana (mediana=1.94172e+07); revisar posible artefacto de parseo.
- monto_real: 270 valor(es) a >1000× de la mediana (mediana=1.2227e+08); revisar posible artefacto de parseo.
### energia-renovable
- energia-renovable: generación eléctrica de Salta (CAMMESA), MWh convertidos a GWh; los flujos se suman por trimestre/año. 'Renovable' = régimen Ley 27.191; la potencia instalada es una foto al último mes disponible.
- energia-electrica: la potencia instalada suma las dos hojas de CAMMESA: la del MEM y la de autogeneradores, donde figura El Tabacal (biomasa, 40 MW). CAMMESA aclara que la de autogeneradores no es potencia firme para el mercado.
### bosques
- bosques: MapBiomas Argentina, Colección 3. El stock por clase sale de la planilla oficial por provincia; el desmonte y la regeneración, del producto de transiciones reducido por departamento en Earth Engine (la planilla sólo trae stock, y la resta entre años es cambio NETO, no desmonte).
- bosques: 2022-2025 son PROVISORIOS —el ráster aplica reglas de fin de serie a los últimos cuatro años y la colección siguiente los reescribe—. Los KPI y la tabla de indicadores se paran en 2021, el último año consolidado, fijando serie='Consolidada'; los gráficos muestran la serie completa con la franja final marcada.
- bosques: desmonte no es lo mismo que pérdida de bosque. `desmonte_bosque_ha` exige conversión a uso antrópico; `bosque_perdido_ha` incluye además el bosque que pasa a arbustal o pastizal (31.000-58.000 ha/año), donde se mezclan degradación, incendios y oscilación de la clasificación entre clases vecinas, que el producto no separa.
- bosques: 'regeneración' no es 'reforestación'. Es vegetación que vuelve sobre suelo que tuvo uso antrópico; no distingue restauración activa de abandono de lotes, y en los últimos años está subestimada por construcción (necesita años posteriores para confirmarse).
- bosques: los niveles no son comparables con Greenpeace ni con la UMSEF —para 2022 MapBiomas da 44.723 ha de desmonte y Greenpeace 15.230 ha, muy probablemente por la definición de bosque—. Usar una sola fuente y leer la tendencia, no el nivel.
- bosques: qc_saltos avisa sobre siete métricas, y en las siete los valores señalados están en el extremo BAJO, no en el alto: son los departamentos de puna —La Poma, Cachi, Molinos, Los Andes—, donde el bosque es marginal (La Poma, 119 ha en 1990, contra una mediana departamental de 122.082 ha). Es la escala real del territorio, no un separador decimal mal leído: los avisos son esperados.
- bosques: límites departamentales FAO GAUL 2025. Los Andes no tiene bosque en ningún año de la serie, así que queda fuera de los rankings y de la grilla.
- superficie_bosque_ha: 16 valor(es) a >1000× de la mediana (mediana=122082); revisar posible artefacto de parseo.
- desmonte_bosque_ha: 9 valor(es) a >1000× de la mediana (mediana=245.8); revisar posible artefacto de parseo.
- desmonte_bosque_primario_ha: 5 valor(es) a >1000× de la mediana (mediana=142.6); revisar posible artefacto de parseo.
- desmonte_bosque_secundario_ha: 8 valor(es) a >1000× de la mediana (mediana=112); revisar posible artefacto de parseo.
- regeneracion_bosque_ha: 17 valor(es) a >1000× de la mediana (mediana=261.3); revisar posible artefacto de parseo.
- bosque_perdido_ha: 1 valor(es) a >1000× de la mediana (mediana=1596.5); revisar posible artefacto de parseo.
- share_bosque_pct: 32 valor(es) a >1000× de la mediana (mediana=56.53); revisar posible artefacto de parseo.
### areas-protegidas
- areas-protegidas: superficie de declaración de cada área (APN y SiPAP, portal de datos públicos de Salta); acumulada por año de creación con la superficie actual. En el CSV provincial la superficie viene corrida a la columna instrumento_legal y el año a tenencia_tierra; el script lo corrige.
- areas-protegidas: fuera de la suma: Abra de Acay; Angastaco; Quebrada de Cafayate; Reserva de Biósfera de las Yungas (sector Salta); Patrimonio de la Humanidad de Qhapaq Ñan; Yaguareté; Tapir; Guacamayo verde.
### transparencia
- transparencia: mide PUBLICACIÓN ACTIVA en canales oficiales en línea, en una fecha. No mide cumplimiento de la ley de acceso a la información, ni la calidad o veracidad de lo publicado, ni lo que el Estado entrega a pedido. Un municipio que publica su presupuesto en papel o en el Concejo Deliberante puntúa 0.
- transparencia: el indicador del Monitor es el relevamiento propio del CESS, que apoya cada puntaje en una URL oficial que cualquiera puede abrir y separa 'no publica' de 'no se pudo verificar'. Lo relevó un asistente de IA con navegador, SIN segundo codificador humano: la metodología pide que una persona del CESS verifique las evidencias, sobre todo las de los 11 municipios con puntaje, antes de darlo por publicado.
- transparencia: efecto piso. Con 49 de 60 municipios en cero, el promedio provincial lo determinan los 11 que puntúan y un ranking de 60 barras sería engañoso. Las lecturas defendibles son el cumplimiento por criterio y el conteo de municipios sobre cero.
- transparencia: no hay retrospectiva posible. Los relevamientos propios de noviembre de 2026 son la línea de base, así que no hay variación interanual. Entre dos tomas, un puntaje puede cambiar porque el gobierno empezó a publicar o porque el relevador buscó mejor: la comparación honesta es criterio por criterio, con la evidencia a la vista.
- transparencia: la vara municipal le queda chica al nivel provincial. Criterios propios de una provincia —deuda, transferencias a municipios, presupuesto ciudadano— no se miden; se dejaron afuera para mantener la comparabilidad. El alcance es sólo el Poder Ejecutivo: Legislatura, Poder Judicial y Ministerio Público quedan fuera.
### gestion-municipal
- gestión municipal: relevamiento propio sobre los 60 municipios del Censo 2022 (matriz de capacidades de gestión municipal). Metodología en `datos/metodologia/Metodologia_Gestion_Municipal_Salta.md`.
- gestión municipal: las series son ACUMULADAS y cuentan municipios, no instrumentos: un municipio entra el año de su primer instrumento y se supone que lo conserva (no se relevaron derogaciones). Cero significa «sin instrumento registrado», no ausencia comprobada.
- gestión municipal: D1.6, Plan de Ordenamiento Territorial provincial: la provincia nunca tuvo uno vigente entre 1985 y 2026.
- gestión municipal: D1.9 tiene un techo legal: sólo pueden dictar Carta Orgánica los municipios de más de 10.000 habitantes (29 de 60). Su porcentaje se calcula sobre ellos; Puna y Pre-Puna no tienen ninguno. La Carta de Rivadavia Banda Norte, sancionada en 2026 y sin publicar, no se cuenta.
- gestión municipal: de los 22 PET elaborados, 13 figuran sólo por título en la biblioteca de la DNPET y no se cotejaron con el documento. «PET verificado» es un subconjunto de «PET elaborado»: no se suman.
- gestión municipal: el índice de capacidades (D1.11) tiene una sola medición (2026). Compara lo que cada municipio tiene con lo que le corresponde por tamaño y rol; se publica de 0 a 100 (el relevamiento lo expresa de 0 a 1). Región y provincia son promedios simples de sus municipios.
### habitat
- hábitat: datos de la planilla del equipo de Territorio, Ambiente y Turismo (v6), que transcribe los censos del INDEC (2010, cuadro H2-D; 2022) y el Anuario de la DGE Salta (cuadros 3.4.1 y 3.4.2.1). Metodología en `datos/metodologia/Metodologia_Habitat_Salta.md`.
- hábitat: el censo cubre todos los hogares de la provincia y la EPH sólo los urbanos (Salta Total Urbano): 69,3 % y 86,2 % de hogares con cloaca en 2022. No son una misma serie.
- hábitat: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
- hábitat: el IPV distingue viviendas (unidades completas) de soluciones habitacionales (ampliaciones y mejoras de una vivienda existente); no se suman como viviendas. «Sin asignar» son intervenciones sin departamento: cuentan sólo en el total provincial. 2024 es el piso de la serie (48 viviendas). Último año: 2025.
### energia-electrica
- energia-renovable: generación eléctrica de Salta (CAMMESA), MWh convertidos a GWh; los flujos se suman por trimestre/año. 'Renovable' = régimen Ley 27.191; la potencia instalada es una foto al último mes disponible.
- energia-electrica: la potencia instalada suma las dos hojas de CAMMESA: la del MEM y la de autogeneradores, donde figura El Tabacal (biomasa, 40 MW). CAMMESA aclara que la de autogeneradores no es potencia firme para el mercado.
### id-innovacion
- id-innovacion: inversión provincial en I+D (millones de $ corrientes y en pesos constantes de 2017) y personal en I+D por función; fuente RICyT/MINCyT. En términos reales la inversión se mantuvo casi estancada (678 en 2017 → 408 en 2024).
### exportaciones
- exportaciones: exportaciones de Salta por rubro y país de destino, base ANUAL del INDEC (COMEX, `Datos_origen_2002_2025.xlsb`, provincia de ORIGEN). Valor FOB en dólares CORRIENTES (sin deflactar) y peso neto. Metodología y controles en `datos-drive/Metodologia_Salta_exportaciones_INDEC_rubro_destino.md`.
- exportaciones: el secreto estadístico oculta el rubro fino de una parte del valor exportado (2021: 20.2 %; 2022: 20.3 %; 2023: 21.1 %; 2024: 27.6 %; 2025: 23.6 %, ya descontado el oro reasignado). Esas operaciones se muestran como categoría propia ('Confidencial (…)'), conservan país de destino y gran rubro, y NO se reparten entre los rubros identificados.
- exportaciones: el oro bajo secreto estadístico se reasigna de 'Confidencial (MOI)' a 'Piedras y metales preciosos'. Es la celda MOI confidencial con destino Estados Unidos (único destino del oro de Salta en los años publicados, cuando esa celda es casi nula); se conserva el valor del INDEC y se valida contra la serie provincial de exportaciones mineras (tolerancia ±15 %): 2021: 167.9 M USD del INDEC contra 167.3 M de la serie provincial; 2024: 206.7 M USD del INDEC contra 218.7 M de la serie provincial; 2025: 286.9 M USD del INDEC contra 297.2 M de la serie provincial.
- exportaciones: participación de los 5 principales rubros identificados (sin 'Confidencial' ni 'Resto de …') en el total exportado: 2021: 69.9 % (Legumbres, Maíz, Piedras y metales preciosos, Tabaco sin elaborar en hojas, Soja); 2022: 70.5 % (Maíz, Legumbres, Piedras y metales preciosos, Tabaco sin elaborar en hojas, Productos químicos inorgánicos); 2023: 70.9 % (Legumbres, Maíz, Piedras y metales preciosos, Productos químicos inorgánicos, Tabaco sin elaborar en hojas); 2024: 62.6 % (Piedras y metales preciosos, Maíz, Legumbres, Tabaco sin elaborar en hojas, Productos químicos inorgánicos); 2025: 64.0 % (Piedras y metales preciosos, Legumbres, Maíz, Productos químicos inorgánicos, Tabaco sin elaborar en hojas).
- exportaciones: `gran_rubro` y `continente` se derivan del primer dígito del código de rubro y de país del INDEC. El máximo detalle de producto con apertura provincial es el rubro; la posición arancelaria (NCM) sólo existe a nivel nacional.
- exportaciones: el control automático de saltos de magnitud marca valores a >1000× de la mediana. NO es un artefacto de parseo: la fuente es binaria (.xlsb leído con pyxlsb, sin separadores que interpretar) y la distribución del comercio es de cola muy larga (la mediana de una celda rubro×país ronda los 135.000 USD y la mayor supera los 380 M). Verificado además contra el total nacional del INDEC, con diferencia de 0,98 USD sobre 87.111 M.
- exportaciones: concentración por país de destino = índice de Herfindahl-Hirschman (suma de los cuadrados de las participaciones en el FOB, escala 0 a 10.000) y su inversa, los destinos equivalentes; desde 2002, sobre la misma base del INDEC. Excluye los destinos 'Indeterminado (continente)', que el INDEC usa desde 2018 para ocultar el país de 3 a 12 % del valor. Metodología en `datos-drive/Metodologia_Salta_exportaciones_HHI.md`.
- fob_usd: 113 valor(es) a >1000× de la mediana (mediana=134582); revisar posible artefacto de parseo.
- peso_ton: 97 valor(es) a >1000× de la mediana (mediana=129.085); revisar posible artefacto de parseo.
### salud
- salud: la apertura territorial de nacimientos es por ÁREA OPERATIVA de residencia (circunscripción sanitaria), no por departamento; el pasaje a departamento lo hace el script de datos-drive/Actualizar_Salud_Estadisticas_Vitales_Salta.md y es una aproximación. La suma de las 47 AO coincide exactamente con el total provincial en los cinco años.
- salud: el detalle departamental de internación existe sólo para 2025; la serie 2021–2025 de internación es provincial. Los cocientes por departamento (ocupación, permanencia, giro, mortalidad) se recalculan sobre los totales sumados de sus establecimientos, no se promedian.
- salud: las tres tablas provinciales del documento fuente se contradicen entre sí (defunciones 2021/2024/2025, nacidos vivos 2025). Se publica la Tabla 1 (Resumen Quinquenal), la única internamente consistente y la única que cierra contra la apertura territorial. El detalle está en datos-drive/Metodologia_Salud_Estadisticas_Vitales_Salta.md.
- salud: las tasas de mortalidad general de 2021 y 2022 no se reproducen con la población que publica el propio documento (la fuente usó proyecciones anteriores a las INDEC 2022–2040); se publican tal como las emitió el MSP.
- salud: 2025 es provisorio en toda la fuente.
### condiciones-vida
- condiciones-vida: privación material de los hogares según el Censo 2022 (INDEC/REDATAM), un solo corte por departamento; xlsx estático elaborado por el CESS (Dimensión I).
### salud-reproduccion
- salud-reproduccion: tasas medias anuales del trienio 2021-2023 (defunciones y nacimientos DEIS) sobre población del Censo 2022; se publican con anio=2023. Un solo corte por departamento; en departamentos chicos las tasas son inestables (pocos casos).
### educacion-aprendizajes
- educacion-aprendizajes: Relevamiento Anual 2025 (primaria y secundaria) y Aprender 2025 (6.º grado), por departamento; xlsx estático elaborado por el CESS (Dimensión III). Los departamentos sin dato confiable en Aprender (ND) se omiten.
### seguridad
- seguridad: suicidios del SATSSBU (2017-2024; tasas medias anuales, publicadas con anio=2024) y del trienio 2021-2023 (DEIS, anio=2023), sobre población del Censo 2022. La serie anual es sólo provincial: por departamento los casos por año son muy pocos.
- seguridad: mortalidad por lesiones de tránsito, tasa media anual 2021-2023 (DEIS), no ajustada por edad.
### seguridad-vial
- seguridad-vial: siniestralidad vial de la ANSV (Observatorio Vial Nacional), que consolida lo que le reporta cada jurisdicción; en Salta, la Subsecretaría de Seguridad Vial. Víctima fatal es la persona que fallece en el lugar o hasta 30 días después del siniestro. Los datos de 2023 en adelante son preliminares y la ANSV los sigue actualizando; las víctimas fatales de Buenos Aires y Mendoza llevan un factor de ajuste de 1,3.
- seguridad-vial: NO es lo mismo que la mortalidad por lesiones de tránsito del tema «Seguridad», que sale de la DEIS. La DEIS cuenta por causa de muerte en el certificado de defunción y la ANSV por siniestro reportado por la jurisdicción: dan números distintos para lo que se lee como lo mismo, y ninguno de los dos corrige al otro.
- seguridad-vial: la cobertura es desigual. La única serie sin huecos es víctimas fatales con su tasa de mortalidad (2016-2025). Los siniestros fatales no están abiertos por jurisdicción en 2025 y el tipo de usuario de la vía se corta en 2022: los informes preliminares posteriores sólo lo publican por región y en porcentaje. La tasa por vehículos es la que publica la ANSV, cada 10 mil vehículos registrados.
- seguridad-vial: el dato más reciente de la ANSV (enero-septiembre de 2026, sin CABA) está en el dataset pero fuera de los gráficos, porque es un acumulado parcial. En ese tramo Salta registra 93 víctimas fatales en 89 siniestros fatales.
- seguridad-vial: la tasa de fatalidad cada 10 mil AUTOMOTORES la calcula el Monitor sobre el parque automotor que publica la DNRPA (promedio de los doce meses del año). No reemplaza a la tasa cada 10 mil vehículos de la ANSV, que usa el parque total: el parque automotor no incluye motos, así que las dos no dan lo mismo y no son intercambiables. Se agrega porque la de la ANSV se corta en 2023 y porque su denominador para el NOA hay que despejarlo, mientras que este está publicado.
- seguridad-vial: el total del país es el publicado por la ANSV, no la suma de las jurisdicciones. El NOA lo calcula el Monitor sumando Catamarca, Jujuy, La Rioja, Salta, Santiago del Estero y Tucumán —la agrupación de la propia ANSV—; sus tasas son cociente de agregados, no promedio de las tasas provinciales.
### patentamiento
- patentamiento: inscripciones iniciales (0 km) y transferencias (usados) de la DNRPA, agregadas por año, mes y provincia. Cada categoría arranca cuando la DNRPA empieza a publicarla: automotores en 2000, motovehículos en 2007 y maquinarias en septiembre de 2013. La categoría «Total» sólo se emite desde que están las tres, para que no se lea como crecimiento lo que es un cambio de cobertura.
- patentamiento: el patentamiento se desploma en diciembre y se dispara en enero, en toda la Argentina y todos los años, porque inscribir en enero da el año modelo nuevo y eso vale en la reventa. Es estacionalidad de la fuente, no un salto del dato: para leer tendencia conviene el grano trimestral o anual.
- patentamiento: el parque automotor de la DNRPA NO incluye motos (son 358.452 automotores en Salta a diciembre de 2024, contra un parque total de 654.998 vehículos que publica la ANSV para 2022). Por eso la tasa de renovación se calcula sólo sobre autos: numerador y denominador son los dos automotor.
- patentamiento: NO se usa el archivo del portal de datos abiertos de Salta, que copia estas mismas series. Está mal: todo 2018 tiene los meses permutados en las seis series, y en autos además está corrido un año (su «2017» es el 2018 real, su «2018» es el 2019 real ordenado de mayor a menor, y el 2017 real —24.227 autos, el año récord— no figura). El cotejo celda por celda está en la metodología.
- patentamiento: el dataset trae las 24 jurisdicciones; este tema muestra Salta. Último dato: 2026-11.
- transferencias: 21 valor(es) a >1000× de la mediana (mediana=1113.5); revisar posible artefacto de parseo.
### azucar-alcohol
- azúcar y alcohol: producción de los ingenios azucareros que releva el Centro Azucarero Argentino, por zafra. La zafra ocupa de mayo a mediados de noviembre, así que el dato anual es una campaña completa y no un año calendario de actividad.
- azúcar y alcohol: el CAA publica por ingenio, no por departamento. Para Salta coinciden: San Isidro está en Campo Santo (General Güemes) y San Martín del Tabacal en Hipólito Yrigoyen (Orán). Es la ubicación de la fábrica, no la del cañaveral: la caña de Tabacal viene de Orán y San Martín, y la de San Isidro de Güemes y Anta.
- azúcar y alcohol: la apertura por ingenio empieza en 2010. Entre 1990 y 2002 la fuente intercambia los dos ingenios de Salta —lo que rotula «San Isidro» es Tabacal y al revés—, y el dataset conserva ese tramo tal como se publica, marcado con calidad «rotulo_dudoso». El total provincial no está afectado y va desde 1990.
- azúcar y alcohol: desde 2016 la fuente informa caña molida BRUTA, y el azúcar obtenido por tonelada de caña baja cerca de un cuarto en todas las provincias por ese solo cambio de definición. Lo que distingue a Salta es que después sigue bajando, y eso sí es real: es caña que va a alcohol en vez de a azúcar.
- azúcar y alcohol: el azúcar refinado y el orgánico recién se publican por separado desde 2023; antes estaban dentro de «blanco». El quiebre de ese año en la composición es de cobertura, no de producción.
- azúcar y alcohol: la fuente no publica alcohol por ingenio entre 1995 y 2006, así que la serie del tablero arranca en 2007 y no en 1990: empalmar los dos tramos cerraría un hueco de trece años sin que se note. El dataset conserva 1990-1994.
- azúcar y alcohol: NOA son las tres provincias azucareras, Jujuy, Salta y Tucumán. «Litoral» es como el CAA rotula a los tres ingenios de Santa Fe, que dejan de moler en el tramo final de la serie.
- azucar_total_t: 1 valor(es) a >1000× de la mediana (mediana=65778); revisar posible artefacto de parseo.
### obras-publicas
- obras públicas: el tema cubre las 2389 obras del padrón con avance 100 %. El padrón trae 558 más, en ejecución o en licitación, que quedan en el CSV pero no en el tablero.
- obras públicas: `categoria` y `accion` son una clasificación propia del CESS sobre el texto de cada obra, no un campo de la fuente. La fuente publica un campo `tipo` de nueve valores en el que «OTRAS» se lleva el 35 % del padrón. 98 obras finalizadas (4.1 %) no las alcanza ninguna regla y quedan en «Otras obras».
- obras públicas: el monto es el de contrato en pesos corrientes y la fuente no informa la fecha del precio —`licitacion_anio` viene en cero en el 82 % de las filas—, así que no se deflacta ni se compara entre años. La medida comparable del padrón es la cantidad de obras.
- obras públicas: el año que trae la fuente es el de finalización PREVISTA, no el de finalización real: hay obras con avance 100 % y fin previsto en 2026. Por eso el tema es un corte del padrón y no una serie anual.
- obras públicas: la ubicación es la declarada por la fuente. Tres registros traen la longitud repetida de la latitud y quedan marcados en el CSV con `coord_valida = 0`.
### consumo-electrico
- consumo eléctrico: el año en curso queda fuera de la vista anual en Consumo eléctrico no residencial y Usuarios no residenciales, porque la fuente todavía no publicó los doce meses y un año parcial dibujaría una caída ficticia. La vista mensual sí llega hasta el último mes publicado.
- consumo eléctrico: el tema cubre SÓLO el segmento no residencial. No es la demanda eléctrica total de la provincia y no se compara con la generación de CAMMESA del tema «Energía eléctrica». La fuente tampoco abre por categoría tarifaria: comercial, industrial y alumbrado público van en la misma bolsa.
- consumo eléctrico: el consumo total es una ESTIMACIÓN, no una medición. La fuente lo construye como usuarios × consumo medio por usuario, y el script lo verifica fila por fila: no es la suma de los medidores.
- consumo eléctrico: la serie de usuarios termina en 2026-06. Desde 2026-07 la fuente repite el último padrón conocido en los 23 departamentos a la vez (2026-07, 2026-08, 2026-09), así que esos meses no son altas y bajas reales y quedan fuera del tablero. El consumo sí se publica completo: el padrón se mueve en torno al 1 % mensual, de modo que el error que arrastra la estimación es chico.
- consumo eléctrico: los usuarios son un stock. Al pasar de mensual a trimestral o anual se promedian los meses; entre departamentos, en cambio, se suman.
### gas-natural
- gas-natural: usuarios en condiciones de ser facturados (ENARGAS, variable NroClientes), Salta, distribuidora Gasnor. Es un stock: el trimestre toma el último mes (mar, jun, sep, dic) y el año, diciembre; sólo períodos cerrados.
- usuarios_gas: 80 valor(es) a >1000× de la mediana (mediana=1049); revisar posible artefacto de parseo.
### emisiones-gei
- emisiones GEI: es el inventario NACIONAL territorializado, no una medición hecha en la provincia. Las emisiones se asignan a cada jurisdicción según los datos de actividad que usó el inventario del país, y lo que no se puede asignar queda en «Jurisdicción sin determinar», que en 2022 son 48,9 millones de toneladas: el 12 % del total nacional y la segunda posición del ranking.
- emisiones GEI: el total se publica con y sin el sector de uso de la tierra. En Salta ese sector —desmonte y cambio de uso del suelo— va de 4,5 millones de toneladas en 2021 a 31,3 en 2013 y gobierna el total de la provincia; sin él se ve lo que pasa con energía, agro, residuos e industria.
- emisiones GEI: los valores negativos son absorciones, no errores. En Salta hay 42 filas negativas, casi todas de «4A. Tierras forestales», y la suma es correcta porque da emisiones netas. Como dentro de cada subsector quedan compensadas contra sus propias emisiones, se publican además sumadas aparte, en la métrica «Absorciones»: entre 300 mil y 840 mil toneladas de CO2e por año.
- emisiones GEI: el CO2 equivalente usa los potenciales de calentamiento a 100 años del Quinto Informe del IPCC (AR5). El metadato oficial se contradice —dice AR5 en un campo y Segundo Informe en otro—, y el cociente entre las dos columnas del dataset confirma AR5 en los quince gases.
- emisiones GEI: la serie llega hasta 2022, que es lo último que Argentina reportó a la CMNUCC en su Primer Informe Bienal de Transparencia.
- emisiones_tco2e: 40 valor(es) a >1000× de la mediana (mediana=4.54805e+06); revisar posible artefacto de parseo.
### mercado-laboral
- mercado laboral: es la EPH TOTAL URBANO, el operativo del tercer trimestre que amplía la muestra a las localidades de 2.000 habitantes o más. Es el único que releva el resto urbano de la provincia (aglomerado 55); la EPH continua, con sus 31 aglomerados, sólo tiene el Gran Salta (aglomerado 23). Hay una observación por año, no una serie trimestral.
- mercado laboral: el total provincial se cotejó contra las cifras publicadas por el INDEC —«EPH total urbano. Principales tasas del tercer trimestre de 2025»— en las cinco tasas que ese informe publica y los cinco años que cubre: 25 de 25 celdas exactas. El corte entre Gran Salta y Resto Salta no lo publica el INDEC y se verificó contra la implementación de referencia del CESS, con 900 de 900 celdas coincidentes.
- mercado laboral: «asalariados sin descuento jubilatorio» NO es la tasa de informalidad del INDEC. El indicador oficial mide ocupación principal informal, un concepto más amplio que incluye a los cuentapropistas no registrados, y da alrededor del 43 % a nivel nacional. Acá se mide sólo a los asalariados a los que no se les descuenta jubilación, y se publica con los dos denominadores de uso corriente.
- mercado laboral: el «total provincia» es el total URBANO. El operativo cubre localidades de 2.000 habitantes o más, así que la población rural dispersa queda afuera de los tres dominios.
- mercado laboral: en 2020 la muestra del Resto Salta cae a la mitad —1.161 casos contra unos 2.200 de un año normal— por las restricciones del relevamiento durante la pandemia. Las tasas de ese año, sobre todo en los cortes por sexo y edad, son menos precisas que las del resto de la serie. El corte más chico de todo el dataset tiene 147 casos.
### aeropuerto
- aeropuerto: dos productos de la ANAC en un mismo tablero. Los aterrizajes (2019-) son sólo los arribos a Salta, abiertos por clasificación, clase de vuelo y aerolínea; la serie histórica (2001-) cuenta movimientos y pasajeros con otra definición y otro corte horario. No cierran entre sí y no se suman ni se empalman: ver `datos/metodologia/Metodologia_Salta_aeropuerto_ANAC.md`.
- aeropuerto: el ranking publica las 10 aerolíneas con más pasajeros y agrupa el resto en «Otras» (el dataset trae 239 explotadores, casi todos de aviación general). Las rutas se emiten en grano trimestral y anual.
- aeropuerto: el control automático de saltos de magnitud marca valores a >1000× de la mediana. NO es un artefacto de parseo: una misma métrica convive en varias aperturas, y la mediana cae sobre las categorías chicas (un vuelo escuela sin pasajeros, una ruta con doce pasajeros al año) mientras el total anual supera los 760.000. Verificado contra el CSV: el total coincide con la suma de cada apertura, al pasajero.
- pax_arribos: 32 valor(es) a >1000× de la mediana (mediana=2841.5); revisar posible artefacto de parseo.
- pax_serie: 32 valor(es) a >1000× de la mediana (mediana=49680); revisar posible artefacto de parseo.
- pax_ruta: 38 valor(es) a >1000× de la mediana (mediana=4267); revisar posible artefacto de parseo.
### supermercados
- supermercados: Encuesta de Supermercados del INDEC, panel NO probabilístico de empresas con alguna boca de al menos 200 m² de salón de ventas. El propio INDEC advierte que las ventas «no se deben considerar aisladamente como un indicador macroeconómico del consumo». La cantidad de bocas no se publica: es el tamaño del panel, no el universo.
- supermercados: mensual desde 2017, sumado por trimestre/año; cada mes se deflacta con el IPC NOA de ese mes y queda en pesos de octubre de 2026 (la base es el último mes publicado del IPC y se mueve con él). La participación en el país se recalcula en cada grano como cociente de los agregados, no promediando los meses.
- supermercados: el control automático de saltos de magnitud marca valores a >1000× de la mediana en las ventas corrientes. NO es un artefacto de parseo: la fuente es XLSX, con valores numéricos nativos, y la serie convive con 86× de inflación entre 2017 y 2026 y con el total del país al lado de Tierra del Fuego. Verificado contra el CSV: la suma de las jurisdicciones da el total del país.
- ventas_corr: 5 valor(es) a >1000× de la mediana (mediana=7.16735e+09); revisar posible artefacto de parseo.
### cemento
- cemento: despachos de la AFCP con DESTINO a cada jurisdicción; no es producción provincial. Bolsa y granel son envases, no usos: en el sector el granel se lee como obra grande y la bolsa como obra chica, pero esa lectura no es una definición de la fuente.
- cemento: la apertura por provincia está congelada en septiembre de 2025 (la AFCP publica despachos nacionales hasta octubre de 2026, sin detalle provincial). El total es el publicado, no «bolsa + granel»: la fuente redondea cada celda por separado y los dos difieren en hasta una tonelada.
### pdes-privacion
- pdes-privacion: CNPV 2010 y 2022, procesamiento de microdatos para el PDES 2030 (J. Paz). 2010 sale del cuestionario ampliado (muestra expandida, con error muestral en departamentos chicos); 2022, del censo completo.
- pdes-privacion: la NBI indígena cambia de pregunta entre censos (2010 por hogar, 2022 autorreconocimiento individual): la variación no es la de una misma población.
- pdes-privacion: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### pdes-salud
- pdes-salud: estadísticas vitales de la DEIS por residencia, en trienios de 2003-2005 a 2021-2023 (fecundidad adolescente, desde 2009-2011). El año del trienio se guarda como su último año. Hoja sal_* de las series anuales: sólo los años observados (los intermedios de la fuente son interpolados).
- pdes-salud: 2024 y 2025 son datos anuales SÓLO del total provincial (DEIS, bases anuales e Información básica 2025), con población base Censo 2022: el salto respecto del último trienio mezcla el cambio real con el cambio de base.
- pdes-salud: nacidos vivos sin peso especificado, sólo trienios 2018-2020 y 2021-2023 (planilla regional del PDES).
- pdes-salud: la TMI departamental es inestable en La Poma, Los Andes, Guachipas, La Caldera y Molinos aun agregando tres años; en Puna y Pre-Puna descansa en pocos casos.
- pdes-salud: los trienios usan proyecciones de población del INDEC base 2010, que el propio INDEC recomienda usar con reservas para Salta.
- pdes-salud: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### pdes-educacion
- pdes-educacion: Relevamiento Anual (educación común) y Aprender Matemática 6.º grado (DiNIEE). Primaria = 1.º a 7.º y secundaria = 8.º a 12.º y 13.º/14.º.
- pdes-educacion: repitencia, sobreedad y secciones múltiples son anuales 2011-2025, y los indicadores de Aprender cubren los operativos 2018, 2021, 2023 y 2025 (hojas edu_* de las series anuales). Matrícula, alumnos por sección, sector, ámbito y los demás niveles de Aprender quedan con 2018 y 2025 (planilla regional del PDES).
- pdes-educacion: la fuente enmascara las combinaciones sector × ámbito con pocos casos y esos casos entran sólo al total: la matrícula departamental está subestimada.
- pdes-educacion: Aprender compara dos cohortes distintas (no sigue a los mismos alumnos) y usa ponderadores; en Guachipas, La Poma y Cachi hay pocos evaluados.
- pdes-educacion: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### pdes-asistencia
- pdes-asistencia: microdatos de los censos 2010 (cuestionario ampliado, ponderado) y 2022; sólo los años censales: los intermedios de la fuente son interpolados.
- pdes-asistencia: 2010, asiste actualmente sobre la población de 3 a 17 años con respuesta; 2022, asiste sobre la población de 3 a 17 en edad escolar, sin ignorados.
- pdes-asistencia: la pregunta indígena cambia entre censos (2010, cuestionario ampliado; 2022, autorreconocimiento en viviendas particulares). Donde hay pocos indígenas (La Candelaria, Rosario de la Frontera, Guachipas, La Caldera) los valores son inestables.
- pdes-asistencia: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### pdes-trabajo
- pdes-trabajo: CNPV 2010 (cuestionario ampliado, con error muestral en departamentos chicos) y 2022 (censo completo), procesamiento de microdatos para el PDES 2030 (J. Paz).
- pdes-trabajo: la tasa de empleo es ocupados de 18 a 64 años sobre la población de 18 a 64 con condición de actividad conocida (hoja T1_11 de las series anuales; sólo los años censales, sin los interpolados).
- pdes-trabajo: la informalidad mide sólo la falta de protección contributiva (ocupados sin descuento ni aporte jubilatorio); la desocupación se lee junto con la actividad.
- pdes-trabajo: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### pdes-delitos
- pdes-delitos: SNIC (Ministerio de Seguridad de la Nación), delitos REGISTRADOS por lugar del hecho, tasas anuales 2013-2025 por cien mil habitantes (hojas seg_* de las series anuales).
- pdes-delitos: en los departamentos chicos un hecho más o menos mueve mucho la tasa de un año (un homicidio en Cachi son 11 por cien mil); por eso el gráfico de cambio compara promedios de tres años: 2023-2025 contra 2013-2015.
- pdes-delitos: las tasas bajas de Puna, Pre-Puna y Valles Calchaquíes pueden reflejar menos denuncias y menor presencia policial; el homicidio es el más comparable.
- pdes-delitos: las 8 regiones del PDES se aproximan con departamentos completos: Puna es sólo Los Andes y Yungas sólo Orán. Las regiones son sumas de conteos departamentales con el indicador recalculado, no promedios; los casos sin departamento entran sólo al total provincial.
### programas del PDES
- 116 indicadores con programa a confirmar (origen «propuesta» en programas_pdes.py).
- 37 indicadores sin programa: Mortalidad por lesiones de tránsito (c/ 100 mil hab.) (seguridad); Víctimas de homicidio doloso (c/ 100 mil hab.) (pdes-delitos); Robos y tentativas de robo (c/ 100 mil hab.) (pdes-delitos); Lesiones dolosas (c/ 100 mil hab.) (pdes-delitos); Abusos sexuales con acceso carnal (c/ 100 mil hab.) (pdes-delitos); Víctimas fatales en siniestros viales (personas) (seguridad-vial); Tasa de mortalidad vial (c/ 100 mil hab.) (seguridad-vial); Víctimas fatales motociclistas (personas) (seguridad-vial); Superficie autorizada a construir (m²) (construccion); Permisos de edificación otorgados (construccion); Participación en la superficie nacional (%) (construccion); Remuneración real (índice dic-23 = 100) (empleo); Empleo registrado en informática (puestos) (empleo); Empresas industriales (empleo); Empresas comerciales (empleo); Empresas de informática (empleo); Préstamos al sector agropecuario (pesos constantes, oct-2026) (financiero); Participación del agro en los préstamos de Salta (%) (financiero); Gasto ejecutado total (pesos constantes, oct-2026) (gobierno); Gasto en personal (pesos constantes, oct-2026) (gobierno); Recursos a municipios (pesos constantes, oct-2026) (recursos-municipios); Coparticipación a municipios (pesos constantes) (recursos-municipios); Gasto en personal (% del gasto primario) (gobierno); Usuarios de gas natural por redes (gas-natural); Inversión en I+D (millones de $ de 2017) (id-innovacion); Investigadores/as y becarios/as (personas) (id-innovacion); D1.7 Municipios con plan urbano aprobado (de 60) (gestion-municipal); D1.8 Municipios con código urbano, de ordenamiento o de edificación (de 60) (gestion-municipal); D1.9 Municipios con Carta Orgánica vigente (de 29 habilitados) (gestion-municipal); D1.10 Municipios con Plan Estratégico Territorial elaborado (de 60) (gestion-municipal); D1.11 Índice de capacidades municipales (0-100, promedio de los 60) (gestion-municipal); Transparencia del Ejecutivo provincial (índice 0-100) (transparencia); Municipios con sitio web oficial (de 60) (transparencia); Superficie de áreas protegidas (ha) (areas-protegidas); Áreas protegidas (% del territorio provincial) (areas-protegidas); Pasajeros arribados (aeropuerto); Vuelos arribados (aeropuerto).
### indicadores estratégicos
- 27 estratégicos (matriz del eje económico-productivo): 27 en el sitio (3 aproximados, con nota) en 33 filas de la tabla; 0 faltan.
### indicadores priorizados
- 61 priorizados: 61 en el sitio (9 aproximados, con nota) en 71 filas de la tabla; 0 faltan: .
### índice sintético
- 65 indicadores en el índice provincial.
- 42 indicadores en el departamental; 23 departamentos en el tablero, Los Andes con 2 ejes.
- Planilla descargas/indice-sintetico.xlsx: sin cambios.
- Fuera del índice — Monto contratado de las obras públicas finalizadas (millones de pesos corrientes) (provincial): Sin rango: el mejor y el peor valor coinciden.
- Fuera del índice — Potencia instalada (MW) (provincial): Sin rango: el mejor y el peor valor coinciden.
- Fuera del índice — D1.11 Índice de capacidades municipales (0-100, promedio de los 60) (provincial): Sin rango: el mejor y el peor valor coinciden.
### tabla de indicadores
- 117 indicadores todavía sin ficha en las notas técnicas (muestran «—» y van al final de su subeje): D2.6 Hogares con desagüe a red cloacal (%), D2.8 Viviendas entregadas por el IPV (unidades), Personas en hogares con NBI (%), Personas en hogares sin agua de red pública (%), Personas indígenas en hogares con NBI (%), Nacidos vivos, Defunciones, Tasa de mortalidad infantil (c/ mil nacidos vivos), Tasa de natalidad (c/ mil hab.), Tasa de mortalidad general (c/ mil hab.), Tasa de mortalidad materna (c/ 10 mil nacidos vivos), Esperanza de vida al nacer (años). Mujeres, Esperanza de vida al nacer (años). Varones, Consultas médicas por habitante, Ocupación de camas en establecimientos públicos (%), Egresos hospitalarios, Camas disponibles (promedio), Tasa de asistencia escolar, 3 a 17 años (%), Tasa de asistencia escolar de la población indígena, 4 a 17 años (%), Matrícula total (alumnos), Egresados de secundaria (alumnos), Repitencia en primaria (%), Sobreedad en primaria (%), Sobreedad en secundaria (%), Aprender 6.º grado, Matemática: alumnos por debajo del nivel básico (%), Alumnos de 6.º que asistieron al jardín desde sala de 3 (%), Cargos docentes, Tasa de empleo, 18 a 64 años (%), Tasa de desocupación, 18 años y más (%), Informalidad laboral, ocupados de 18 a 64 años (%), Brecha de participación varones-mujeres, 18 a 64 años (p.p.), Tasa de actividad de mujeres, 18 a 64 años (%), Tasa de actividad de varones, 18 a 64 años (%), Víctimas de homicidio doloso (c/ 100 mil hab.), Robos y tentativas de robo (c/ 100 mil hab.), Lesiones dolosas (c/ 100 mil hab.), Abusos sexuales con acceso carnal (c/ 100 mil hab.), Víctimas fatales en siniestros viales (personas), Tasa de mortalidad vial (c/ 100 mil hab.), Víctimas fatales motociclistas (personas), Rendimiento de maíz (kg/ha), Rendimiento de poroto (kg/ha), Rendimiento de trigo (kg/ha), Producción de boratos (toneladas), VAB de minas y canteras (millones de $ de 2004), Participación de minas y canteras en el VAB (% del VAB), Participación de industria y comercio en el VAB (% del VAB), Azúcar producido en Salta (toneladas), Alcohol producido en Salta (m³), Caña de azúcar molida en Salta (toneladas), Cemento despachado a Salta (toneladas), Cemento despachado a granel (toneladas), Vehículos patentados (0 km), Motos patentadas (0 km), Parque automotor (automotores), Ventas de supermercados (pesos constantes), Operaciones de compra en supermercados, Empleo registrado en agricultura, ganadería y pesca (puestos), Empleo registrado en minas y canteras (puestos), Empleo registrado en la industria manufacturera (puestos), Empleo registrado en el comercio (puestos), Empleo registrado en informática (puestos), Tasa de desocupación (EPH total urbano), Asalariados sin descuento jubilatorio (sobre ocupados), Tasa de empleo (EPH total urbano), Tasa de actividad (EPH total urbano), Empresas industriales, Empresas comerciales, Empresas de informática, Préstamos al sector agropecuario (pesos constantes, oct-2026), Participación del agro en los préstamos de Salta (%), Recursos tributarios propios (% de ingresos totales), Gasto en personal (% del gasto primario), Inversión real directa (% del gasto primario), Consumo eléctrico no residencial (MWh), Usuarios no residenciales del servicio eléctrico, Obras públicas finalizadas, Monto contratado de las obras públicas finalizadas (millones de pesos corrientes), Obras públicas finalizadas en establecimientos educativos, Accesos a internet fijo cada 100 hogares, Accesos a internet fijo, Índice compuesto de conectividad (puntos (0-100)), Subíndice de velocidad de internet fijo (puntos (0-100)), Subíndice de tecnología de internet fijo (puntos (0-100)), Usuarios de gas natural por redes, Velocidad media de bajada (Mbps), Participación de la fibra óptica en los accesos a internet fijo (%), Exportaciones mineras (millones US$), Exportaciones de litio (millones US$), Exportaciones MOA (% del total), Exportaciones MOI (% del total), Destinos equivalentes de las exportaciones, Participación de los 5 principales rubros exportados (%), D1.7 Municipios con plan urbano aprobado (de 60), D1.8 Municipios con código urbano, de ordenamiento o de edificación (de 60), D1.9 Municipios con Carta Orgánica vigente (de 29 habilitados), D1.10 Municipios con Plan Estratégico Territorial elaborado (de 60), D1.11 Índice de capacidades municipales (0-100, promedio de los 60), Transparencia del Ejecutivo provincial (índice 0-100), Municipios con sitio web oficial (de 60), Superficie de bosque nativo (ha), Desmonte anual de bosque (ha), Regeneración de bosque (ha), Bosque sobre la superficie provincial (%), Emisiones de gases de efecto invernadero (toneladas de CO2e), Emisiones de GEI sin el sector de uso de la tierra (toneladas de CO2e), Participación de Salta en las emisiones de GEI del país (%), Participación renovable en la generación (%), Generación de energía renovable (GWh), Superficie de áreas protegidas (ha), Áreas protegidas (% del territorio provincial), Pasajeros arribados, Vuelos arribados, Ocupación de habitaciones (%), Viajeros, Pernoctaciones (noches), Estadía media (noches).
### fuente en la tabla de indicadores
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): APN y Sistema Provincial de Áreas Protegidas, vía datos públicos de Salta
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): BCRA — Préstamos por actividad y provincia (series estadísticas, vol3_ser)
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): ENACOM (datos abiertos de internet); índice elaborado por el CESS
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): ENARGAS — Ente Nacional Regulador del Gas (Datos operativos)
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): OEDE — Observatorio de Empleo y Dinámica Empresarial (Min. de Trabajo)
- Fuente sin forma corta en catalog.FUENTE_CORTA (la tabla la muestra completa): Permisos de edificación — INDEC; DGE y Censo (2019-2020)
### clase de los indicadores
- 27 de 206 indicadores están clasificados como «De oferta o proceso»; los demás, como «De resultados» (`tipo` en el spec, ver catalog.py).
- De oferta o proceso — Sociocultural / Salud: Consultas médicas por habitante
- De oferta o proceso — Sociocultural / Salud: Ocupación de camas en establecimientos públicos (%)
- De oferta o proceso — Sociocultural / Salud: Egresos hospitalarios
- De oferta o proceso — Sociocultural / Salud: Camas disponibles (promedio)
- De oferta o proceso — Sociocultural / Educación: Alumnos por establecimiento. Secundaria
- De oferta o proceso — Sociocultural / Educación: Alumnos por cargo docente. Secundaria
- De oferta o proceso — Sociocultural / Educación: Cargos docentes
- De oferta o proceso — Económico-productivo / Actividad y productividad: Superficie sembrada (ha)
- De oferta o proceso — Económico-productivo / Actividad y productividad: Pozos en producción
- De oferta o proceso — Económico-productivo / Empleo y capacidades: Empresas industriales
- De oferta o proceso — Económico-productivo / Empleo y capacidades: Empresas comerciales
- De oferta o proceso — Económico-productivo / Empleo y capacidades: Empresas de informática
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Gastos totales (pesos constantes, oct-2026)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Gasto ejecutado total (pesos constantes, oct-2026)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Gasto en personal (pesos constantes, oct-2026)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Recursos a municipios (pesos constantes, oct-2026)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Coparticipación a municipios (pesos constantes)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Puntos de acceso al sistema financiero sin agentes (c/ 10 mil adultos)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Gasto en personal (% del gasto primario)
- De oferta o proceso — Económico-productivo / Inversión y financiamiento: Inversión real directa (% del gasto primario)
- De oferta o proceso — Económico-productivo / Infraestructura y logística: Potencia instalada (MW)
- De oferta o proceso — Económico-productivo / Infraestructura y logística: Usuarios de gas natural por redes
- De oferta o proceso — Económico-productivo / Infraestructura y logística: Velocidad media de bajada (Mbps)
- De oferta o proceso — Económico-productivo / Infraestructura y logística: Participación de la fibra óptica en los accesos a internet fijo (%)
- De oferta o proceso — Económico-productivo / Innovación y mercados: Inversión en I+D (millones de $ de 2017)
- De oferta o proceso — Económico-productivo / Innovación y mercados: Investigadores/as y becarios/as (personas)
- De oferta o proceso — Territorio, ambiente y turismo / Territorio: Municipios con sitio web oficial (de 60)

## Control (filas por tema)
- `educacion`: 11202 filas, cobertura 2011–2024.
- `vitivinicultura`: 132 filas, cobertura 2015–2025.
- `produccion-energia`: 3150 filas, cobertura 2018–2026.
- `empleo`: 4432 filas, cobertura 2015–2025.
- `turismo`: 996 filas, cobertura 2019–2025.
- `agricultura`: 3932 filas, cobertura campañas 2018/19–2024/25.
- `gobierno`: 269 filas, cobertura 2015–2025.
- `resultado-fiscal`: 1876 filas, cobertura 2021–2026.
- `recaudacion`: 3492 filas, cobertura 2021–2026.
- `ganaderia`: 3323 filas, cobertura 2012–2025.
- `pbg`: 760 filas, cobertura 2004–2023.
- `mineria`: 3204 filas, cobertura 2007–2025.
- `financiero`: 2731 filas, cobertura 2019–2026.
- `conectividad`: 837 filas, cobertura 2015–2026.
- `conectividad-icc`: 333 filas, cobertura 2014–2026 (por departamento, desde 2026).
- `construccion`: 1837 filas, cobertura 2019–2026 (por municipio, desde 2021).
- `recursos-municipios`: 10044 filas, cobertura 2021–2026.
- `energia-renovable`: 238 filas, cobertura 2019–2026.
- `bosques`: 8472 filas, cobertura 1985–2025 (consolidado hasta 2021).
- `areas-protegidas`: 420 filas, cobertura 1948–2026.
- `transparencia`: 123 filas, cobertura Toma 2026 (municipios 04-11, provincia 07-11).
- `gestion-municipal`: 3765 filas, cobertura 1985–2026 (índice: 2026).
- `habitat`: 673 filas, cobertura Censos 2010 y 2022; EPH 2021–2025; IPV 2017–2025.
- `energia-electrica`: 238 filas, cobertura 2019–2026.
- `id-innovacion`: 54 filas, cobertura 2003–2024.
- `exportaciones`: 5407 filas, cobertura 2021–2025.
- `salud`: 652 filas, cobertura 2020–2025.
- `condiciones-vida`: 528 filas, cobertura 2022 (Censo).
- `salud-reproduccion`: 770 filas, cobertura 2021–2023 (trienio).
- `educacion-aprendizajes`: 748 filas, cobertura 2025.
- `seguridad`: 361 filas, cobertura 2017–2024.
- `seguridad-vial`: 2929 filas, cobertura 2016–2025.
- `patentamiento`: 4511 filas, cobertura 2000–2026.
- `azucar-alcohol`: 3175 filas, cobertura 1990–2025.
- `obras-publicas`: 1854 filas, cobertura Padrón 2020–2026.
- `consumo-electrico`: 2112 filas, cobertura 2024–2026.
- `gas-natural`: 931 filas, cobertura 2000–2026.
- `emisiones-gei`: 990 filas, cobertura 2010–2022.
- `mercado-laboral`: 3000 filas, cobertura 2016–2025.
- `aeropuerto`: 9170 filas, cobertura 2001–2026.
- `supermercados`: 17160 filas, cobertura 2017–2026.
- `cemento`: 15392 filas, cobertura 2017–2025.
- `pdes-privacion`: 288 filas, cobertura Censos 2010 y 2022.
- `pdes-salud`: 1062 filas, cobertura Trienios 2003-2005 a 2021-2023; provincia, 2024 y 2025.
- `pdes-educacion`: 4411 filas, cobertura 2011–2025.
- `pdes-asistencia`: 192 filas, cobertura Censos 2010 y 2022.
- `pdes-trabajo`: 768 filas, cobertura Censos 2010 y 2022.
- `pdes-delitos`: 1792 filas, cobertura 2013–2025.
