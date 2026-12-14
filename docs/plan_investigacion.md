# Plan de investigación (v1, 2026-12-14)

Escrito antes de extraer ninguna rejilla, salvo el piloto de `pilot/` (tres estaciones y las entradas de CHIRPS de 2019 y 2023).

## Las tres preguntas (research-depth)
1. **La idea.** Los días de lluvia que GSOD y GHCN-Daily registran como cero entran en los productos de
   lluvia en rejilla y crean sequedad falsa alrededor de las estaciones afectadas.
2. **El borde.** CHIRPS documenta un filtro de falsos ceros y MSWEP V3 filtra estaciones. El artículo previo
   (doi:10.5281/zenodo.25078665) midió la pérdida en la estación y la siguió hasta GHCN-Daily. En las búsquedas
   hechas no apareció ningún estudio que mida cuánta pérdida pasa esos filtros ni cuánto cambia la rejilla.
3. **El resultado que movería el borde.** El cambio de lluvia en la rejilla causado por la pérdida, por producto,
   con su alcance en km, y la fracción de casos en que cambia la categoría de sequía.

## Datos
| Dato | Uso |
|---|---|
| Máscara estación-año (37,407 filas) del artículo previo | tratamiento: afectada / limpia, fracción perdida |
| CHIRPS v2 y v3: valores de estación por mes y lista de estaciones usadas | qué entra y qué pasa el filtro |
| CHIRPS v2 y v3 mensual (0.05°) | resultado |
| CHIRP v2 y v3 mensual (solo satélite) | contrafactual sin estaciones |
| CPC Unified diario (0.5°), GPCC Monitoring mensual | resultado en productos basados en pluviómetros |
| Pluviómetros independientes del artículo previo | verificación externa |

## Diseño
- **Unidad:** estación con prueba en la máscara, latitud < 60° (v3) o < 50° (v2).
- **Tratadas:** limpias en 2019 y afectadas en 2023 o 2024. **Controles:** limpias en 2019 y en ese mismo año.
- **Resultado principal:** cambio, entre 2019 y el año afectado, de log(producto anual / CHIRP v3 anual) en la celda
  de la estación. Dividir por CHIRP quita la lluvia real que ve el satélite.
- **Estimador principal:** diferencia entre cada tratada y la media de sus controles más cercanos (hasta 5, a menos de
  1,000 km y a más de 100 km de cualquier estación afectada ese año). Intervalo por remuestreo de bloques de 5°.
- **Alcance:** lo mismo en anillos de 0-10, 10-25, 25-50, 50-100 y 100-150 km.
- **Dosis:** relación con la fracción de días perdidos.

## Pruebas que podrían tumbar la idea
1. **Placebo temporal:** el mismo estimador entre 2016-2018 y 2019 debe dar cero.
2. **Entrada o salida:** separar "la estación entra con un valor falso" de "la estación deja de usarse".
   Si todo el efecto viene de estaciones que salen, no es sequedad falsa sino pérdida de información.
3. **Control negativo:** CHIRP frente a ERA5 no debe cambiar en las tratadas (el satélite no usa estas estaciones).
4. **Sin EE.UU.:** el resultado debe mantenerse fuera de EE.UU.

## Reglas de decisión (fijadas antes de ver los resultados)
- **Hay efecto en un producto** si el intervalo del 95 % del estimador principal excluye cero y el del placebo
  incluye cero.
- **Si CHIRPS no muestra efecto,** se publica como cota: el filtro funciona, y se informa el efecto máximo
  compatible. El foco pasa entonces a CPC y GPCC, con la misma pregunta.
- **Si el placebo falla,** no se interpreta el efecto hasta explicar por qué.
- No se cambia el resultado principal después de verlo; todo análisis añadido se marca como exploratorio.

## Límites conocidos
- La máscara tiene barrido completo solo en 2019, 2023 y 2024.
- El cruce con CHIRPS es por coordenadas: puede tomar una estación vecina.
- CHIRP no es la verdad; sirve como referencia que no usa estas estaciones mes a mes.

## Adenda 1 (2026-12-14, antes de calcular ningún efecto de 2024)
**Visto hasta aquí:** solo 2023. Efecto medio en la celda: CHIRPS v3 -2.7 % [-5.5, +0.3], v2 -1.5 % [-4.2, +1.1], CPC
-6.6 % [-14.0, +0.6], GPCC +0.2 % [-4.2, +4.6]. Todos los intervalos incluyen cero: según la regla fijada, con 2023 no
hay efecto medio. La separación prevista en la prueba 2 da, para estaciones que siguen en la mezcla, log -0.061
[-0.107, -0.009] en v3 (n = 51) y -0.054 [-0.099, -0.011] en v2 (n = 35), y cerca de cero para las que CHIRPS no usa.

**Predicción para 2024, que actúa como prueba independiente:**
- P1. En las estaciones que siguen en la mezcla, el efecto en v3 es negativo y su intervalo del 95 % excluye cero.
- P2. En las estaciones que CHIRPS nunca usa, el intervalo incluye cero.
- P3. El placebo 2016-2018 a 2019 incluye cero en ambos grupos.

**Riesgo conocido de antemano:** en 2024 la fuente GTS de CHIRPS conserva la lluvia en la estación afectada mediana
(razón 1.02 frente a 2019; en 2023 era 0.81), así que el efecto puede ser menor. Si P1 falla, se informa como
no replicado y el hallazgo de 2023 se presenta como exploratorio. El resultado principal sigue siendo el efecto medio
de todas las tratadas en 2023 y 2024.

**Exploratorio (no previsto):** la fracción de celdas con caída mayor del 20 % frente a sus controles.

## Adenda 2 (2026-12-14, con 2024 calculado)
**Error corregido.** Los archivos mensuales de CHIRP v3 de octubre y noviembre de 2024 están publicados sin
georreferencia. La primera extracción leyó celdas equivocadas en esos dos meses (vacías en el norte, valores falsos en
el sur). Ese cálculo se descartó. El extractor ahora comprueba la rejilla de cada archivo, y los 432 archivos se
contrastaron con su producto hermano (correlación mínima 0.875).

**Predicciones de la adenda 1, en v3:**
- P1 **falla**: en 2024 las estaciones que siguen en la mezcla dan log +0.010 [-0.026, +0.046] (n = 76). El -6 % de
  2023 no se replica y queda como exploratorio.
- P2 se cumple: -0.025 [-0.059, +0.013] en las que CHIRPS no usa (n = 72).
- P3 se cumple.

**Resultado principal, 2023 y 2024 juntos:** CHIRPS v3 -1.3 % [-3.2, +0.8], CHIRPS v2 -1.7 % [-3.7, +0.5], GPCC +1.0 %
[-2.3, +4.1]: sin efecto medio detectable. CPC Unified -5.5 % [-10.0, -1.1] con placebo -0.1 % [-3.1, +2.9]: cumple la
regla. Son cuatro productos y la regla no preveía corrección por comparaciones múltiples: se informa también.

**Consecuencia, según la regla fijada:** CHIRPS se informa como cota y el foco pasa a CPC Unified.
GPCC no tiene placebo con los datos descargados (su serie Monitoring v2022 empieza en 2019).

## Adenda 3 (2026-12-14, análisis exploratorio, fijado antes de calcularlo)
**Visto:** en el dominio del plan (< 60°) CPC cae frente a ERA5 en las mismas 275 estaciones-año (log -0.077 [-0.123,
-0.034]). Con las estaciones al norte de 60° la media pasa a -0.018 [-0.088, +0.053]; se informan ambas. El control
CHIRP/ERA5 incluye cero. Los pluviómetros no deciden la media (34 casos), pero muestran casos extremos.

**Definición fija de "caída grave":** más del 20 % por debajo de sus controles frente a CHIRP v3 **y** frente a ERA5.
- T1. La fracción de caídas graves en CPC es mayor en las afectadas que en estaciones limpias tratadas como si
  fueran afectadas (mismo estimador), con intervalo de la diferencia que excluye cero. La misma fracción al alza
  (+25 % en ambas) sirve de control de ruido.
- T2. Mecanismo: CPC se alimenta del GTS. Las caídas graves se concentran en las afectadas cuya fuente GTS (la que publica
  CHIRPS v3) perdió la lluvia (total anual < 60 % del de 2019, 10 meses o más en ambos años).

**Resultado de la adenda 3.**
- T1 se cumple en CPC: caída grave en 14.5 % de las afectadas (40 de 275) frente a 4.6 % de las limpias; diferencia 9.9
  puntos [4.9, 15.5], y se repite en 2023 y en 2024. Al alza no hay diferencia (1.4 puntos [-1.5, +4.5]).
- T2 es solo parcial: 7 de 22 (32 %) si el GTS perdió la lluvia y 14 de 90 (16 %) si no, con muy pocos casos. En las
  limpias según GSOD la relación es clara (40 de 176, 23 %, frente a 126 de 3,247, 4 %).

## Adenda 4 (2026-12-14, paso de sequía, fijado antes de calcularlo)
- Categoría: percentil del total anual de CPC dentro de su propia serie 1991-2020 (25 años válidos o más), con los
  umbrales del U.S. Drought Monitor: <= 20 % (D1), <= 10 % (D2), <= 5 % (D3).
- S1. Fracción en D2 o peor y en D3 o peor, afectadas frente a limpias, con la misma diferencia por bloques.
- S2. Contrafactual en las afectadas: el total de CPC se divide por exp(efecto frente a controles), con CHIRP v3 y con
  ERA5 por separado, y se cuenta cuántas cambian de categoría en cada sentido. Las mismas cuentas en las limpias dan el
  ruido del método.
- Límite: la serie de CPC cambia de red de estaciones (versión retrospectiva hasta 2005, tiempo real desde 2006).

## Adenda 5 (2026-12-14, tras la auditoría independiente; escrita antes de calcular el placebo con dos referencias)
**Correcciones a lo escrito arriba**
- "Registrados como cero" es inexacto para el conjunto: la máscara marca días sin valor húmedo en GSOD, cero **o**
  faltante. De las 275 afectadas en CPC, en 141 dominan los ceros y en 134 los faltantes. Se dirá "perdidos".
- La adenda 3 dice "fijado antes de calcularlo". Es cierto para la comparación con las limpias, pero la fracción de
  las afectadas (0.145) ya se había visto al escribirla. Sus resultados se tratan como exploratorios.
- 2023 y 2024 comparten la base de 2019 y 48 estaciones: no son réplicas independientes.
- "Tres veces más frecuente" compara con limpias de todo el mundo. Dentro del mismo país y año la diferencia baja de
  9.9 a 7.3 puntos [1.8, 13.5], cerca del doble. Esta pasa a ser la cifra principal.
- El efecto medio de CPC no pasa la corrección por cuatro productos (intervalo al 98.75 %: [-0.123, +0.004]) y depende
  de pocos casos (mediana -1.3 %). No se escribirá "CPC es 5.5 % más seco".
- Los pluviómetros confirman 5 de los 8 casos graves que cubren y desmienten 3 (Barcelona, Worthington y Malmen, 2023).
- Barrera pendiente: con una sola referencia (CHIRP), las celdas afectadas ya eran más ruidosas **antes** de la pérdida.

**Prueba decisiva (regla fijada ahora).** Base común 2016-2018, dos referencias (CHIRP v3 y ERA5), comparación dentro
del mismo país y año. Caída grave nueva: más del 20 % bajo los controles en ambas **y** caída propia de CPC frente a
ambas.
- Exceso del año afectado: afectadas menos limpias en 2023 o 2024. Exceso placebo: lo mismo en 2019, cuando todas
  estaban limpias.
- **Si exceso menos placebo excluye cero,** se afirma que las caídas aparecen con la pérdida.
- **Si lo incluye,** se dice que CPC falla más donde GSOD falla, sin atribuirlo al inicio de la pérdida.
- Prueba inversa: las afectadas en 2019 y limpias después deben **subir** frente a controles del mismo país. La
  auditoría ya la calculó con otro código (log +0.151 [+0.064, +0.245]), así que aquí es solo una réplica.
- Todo se separa en ceros y faltantes (`lost_mostly`).

**Resultado de la prueba decisiva (adenda 5), CPC Unified, dentro del mismo país y año (n = 250).**
- Caídas graves en el año afectado: exceso +9.5 puntos [2.3, 17.2]. Placebo en 2019: +2.8 [-0.7, 6.9].
- **Exceso menos placebo: +6.6 puntos [-0.2, 13.8]. Incluye cero.** Según la regla, no se atribuyen las caídas al inicio
  de la pérdida. Se dice que CPC falla más a menudo donde GSOD pierde lluvia.
- Al alza: -0.9 puntos [-5.6, 3.3].
- Sin Canadá ni Italia el exceso del año afectado es +4.8 [-2.1, 11.6]: el resultado depende de esos dos países.
- Prueba inversa (n = 117): CPC sube al recuperarse la estación, log +0.140 [0.056, 0.231] frente a CHIRP y +0.130 [0.045,
  0.229] frente a ERA5. Apoya la atribución, pero ya se conocía y no estaba en el plan inicial.
- CHIRPS: exceso de caídas graves -0.2 puntos [-2.6, 1.8] en v3 y +1.0 [-1.5, 3.3] en v2. Es la cota del artículo.

## Adenda 6 (2026-12-14, corrección de la adenda 5)
La cifra "7.3 puntos [1.8, 13.5]" de la auditoría exige 3 o más estaciones limpias por país y año. El código comprometido
no exige mínimo y da 4.9 [-1.4, 12.9] con la misma base de 2019: incluye cero. La diferencia viene sobre todo de Chile
2024, cuyas dos únicas limpias también caen en CPC. **No se usará 7.3 como cifra principal.** El análisis principal
sigue siendo el comprometido (base 2016-2018, sin mínimo), y la sensibilidad a esa regla se publica completa en
`results/decisive/stratum_rule.csv`. El veredicto de la prueba decisiva no cambia con lo que salga de ella.

## Adenda 7 (2026-12-14, tras la revisión final; escrita antes de regenerar los resultados)
- **Remuestreo sin converger.** Los intervalos usaban 2,000 remuestras (4,000 en las colas). El revisor mostró que el límite
  inferior de la prueba decisiva oscila entre -0.4 y +0.6 con 2,000, y que con 100,000 queda en +0.2 (intervalo 0.2 a 13.7).
  Todos los intervalos pasan a 100,000 remuestras con semilla fija por estimación.
- **Consecuencia para la regla de la adenda 5:** convergida, la regla se cumple por unos 0.2 puntos; en la corrida
  comprometida no se cumplía. El artículo da las dos cifras y **no afirma la atribución**: el margen es menor que la
  diferencia entre dos métodos de intervalo (el básico da -0.4 a 13.1) y el resultado depende de Canadá e Italia.
- **GPCC Monitoring v2022 sí tiene 2016-2018** (el servidor guarda 1982-2026). Se corrige lo dicho en la adenda 2, se
  extraen esos años y GPCC entra en el placebo y en la prueba decisiva.
- La prueba inversa ya se conocía cuando entró en el plan. Se informa así, con su mediana y sus colas.

**Resultado tras la adenda 7** (100,000 remuestras): prueba decisiva +6.6 puntos [0.1, 13.7]; intervalo básico [-0.4, 13.2].
Placebo de GPCC -1.2 % [-3.5, +1.1]. En las estaciones que se recuperan, el exceso de caídas graves pasa de 12.7 puntos
[4.4, 21.2] en 2019 a 1.6 [-3.0, 6.3]. Documentación de CPC leída: filtra ceros del GTS con su propio índice (Chen y Xie,
2008), dato que faltaba en el borrador.

## Adenda 8 (2026-12-14, tras la segunda revisión del texto final)
- **Descripción corregida.** "La mayoría de las afectadas sigue en CHIRPS" era falso: CHIRPS v3 nunca usó 137 de las 290
  estaciones-año afectadas. Usaba 149 en 2019 y conservó 132. Donde la estación sigue, el cambio es -1.8 % [-4.7, +1.4].
- La prueba del GTS deja de presentarse como apoyo: 7/22 frente a 14/90 da p = 0.12 (Fisher), y en las limpias un GTS bajo
  suele ser un año seco real (CHIRP y ERA5 bajan 26 % en mediana).
- Se informan los subgrupos previstos que faltaban: CPC fuera de EE.UU. -7.1 % [-13.1, -1.0]; sin relación clara con la dosis.
- Límite inferior de la prueba decisiva con otras 40 semillas: entre 0.03 y 0.17 puntos (`results/paper_checks.json`).
