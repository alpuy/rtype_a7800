# Hacia las 60 imágenes por segundo

El juego da ahora un paso por cuadro de televisión (60 por segundo; antes 50, como un C64 europeo). La música no cambia de ritmo.
Cuando no hay tiempo se pierde hasta un paso de cada seis, de modo que nunca va más despacio que el original europeo.

## Qué se ha hecho más barato

- **Colisiones.** `src/collide.s` sustituye al bucle original `$17FB-$19F5`. Se comparó con él en un 6502 simulado, con la memoria de
  partidas reales (idéntico) y con variaciones al azar: solo difiere en un píxel, a veces, en el borde superior de la nave.
- **Scroll.** Las listas de fondo se corrigen por columnas y solo se buscan tramos que salen al cruzar un borde de carácter.
- **Piezas juntas.** En los jefes, las piezas contiguas del mismo color se guardan seguidas en la ROM (`tool/gfx.py`) y
  `src/sprites.s` las une en un solo objeto. Menos objetos es menos trabajo para el procesador y menos DMA. El jefe 8 pasa de 95
  objetos a 55 y el 1 de 146 a 124. No se unen piezas de paletas distintas.
- **Filas enteras.** El jefe 5 son filas de 5 bolas que guardan siempre las mismas distancias: cada fila es un dibujo de la ROM. Hay dos
  por fila; si las bolas no coinciden en su dibujo se usa el de la mayoría (el C64 las cambia de una en una).
- **Grupos.** El jefe 4 son tres grupos que casi solo se mueven a los lados. `src/boss4.s` conserva sus objetos y cambia la X de cada
  grupo. El byte bajo de la dirección de la pieza dice de qué grupo es.
- **Código en huecos.** `src/init.s` va en el banco 11 y `src/parts.s` en las columnas libres de las páginas de caracteres.

## El escenario

Ya funciona así: las celdas contiguas de la misma paleta son un único objeto y MARIA lee el mapa directamente de la ROM. Guardarlo
además como dibujo, sin caracteres, ahorraría DMA, pero cada nivel ocuparía unos 60-75 KB y MARIA solo ve 32 KB de ROM intercambiable a la vez, que
comparte con sprites y código. También se perdería la animación por caracteres.

## Medidas (MAME, jugador automático)

Imágenes distintas por segundo, medidas en tramos de 5 segundos:

| Nivel | Recorrido | Jefe |
|---|---|---|
| 1 | 44-58, bajadas a 32-40 | 36-38 (19-27 mientras entra) |
| 2 | 51-60, bajada a 45 | 60 |
| 3 | 54-59 | |
| 4 | 42-59 | 35-55 |
| 5 | 47-59 | 58-60 |
| 6 | 54-60 | |
| 7 | 41-59, bajada a 35 | |
| 8 | 59-60 | 55-58 |

Pasos del juego por cada 300 cuadros: entre 255 y 300.
