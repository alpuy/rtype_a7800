# Motor gráfico y plan

## Diferencia con Giana Sisters

MARIA lee el **mapa directamente de la ROM**: no hay pantalla en RAM ni columnas que copiar. El scroll
solo mueve punteros. Cada nivel ocupa un banco de 16 KB:

| Rango | Contenido |
|---|---|
| `$8000-$87FF` | 256 caracteres, una línea por página |
| `$8800-$ADFF` | Mapa, 19 × 512 |
| `$AE00` | Punteros de fila, colores y última posición |
| `$B000` | Tramos: paleta (3 bits) y ancho (5 bits), ya con el formato de la cabecera de MARIA |

## Tramos y DMA

Un tramo sigue mientras haya una paleta válida para todos sus caracteres. Sin límite, una fila llegaba a
32 tramos y 566 ciclos. El conversor fusiona los más baratos hasta dejar 14 por ventana:

| Nivel | DMA máximo por línea | Celdas con otro color |
|---|---|---|
| 1 | 376 | 0 % |
| 2 | 386 | 0,8 % |
| 4 | 386 | 14,8 % |
| 5 | 386 | 5,7 % |
| 6 | 346 | 0 % |
| 7 | 386 | 0,3 % |
| 8 | 386 | 1,8 % |

Es solo el fondo: **los sprites tendrán que caber en lo que queda de unos 420 ciclos.**

## Listas

Doble búfer. Cada búfer va dos imágenes por detrás: se restan los píxeles avanzados a cada tramo; con una columna
nueva se parchean el primero y el último; la fila se rehace solo si entra o sale un tramo.

Rehaciéndolo todo se perdían 599 de 900 imágenes. Así se pierden 258 (404 con scroll rápido) en el nivel 1.
Rehacer filas sigue siendo lo caro. Siguiente mejora: insertar y borrar solo el tramo que cambia.

## Lo que falta, por orden

1. **Presupuesto de memoria.** Es el mayor riesgo. Mientras se dibuja deben estar visibles a la vez el mapa
   (9,5 KB), hasta 181 sprites (unos 13 KB), los caracteres y unos 22 KB de código. No caben en 32 KB de ROM:
   habrá que llevar a RAM una ventana del mapa, repartir los sprites entre bancos o ambas cosas.
2. Separar código, datos y variables de `$0815-$5FFF` y reubicarlo.
3. Sustituir las 5 interrupciones de ráster por una NMI y dibujar los 18 sprites.
4. Colisiones, que en el C64 podrían usar el VIC (sin revisar).
5. Nivel 3, título, final y sonido por POKEY.

## Error que conviene recordar

Las tablas por fila se solapaban con el final del segundo búfer de listas (19 × 100 bytes son `$76C`): aparecían
trozos de fondo en otro sitio. Conviene comprobar los tamaños al ensamblar.
