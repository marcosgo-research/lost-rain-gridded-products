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
