# Nivel 3, velocidad, título y final

## Nivel 3

La nave es un dibujo fijo de 79 x 23 caracteres (`$8E6C`). En el C64, `$3702` la mueve con dos listas de tramos (`$3AE4`-`$3B73`):
duración, velocidad y dirección, una en horizontal y otra en vertical. Los enemigos y las balas se desplazan con ella.

- `src/level3.s` sigue esas listas y dibuja la nave con tramos de tiras, recortados a la pantalla.
- El movimiento vertical fino cambia la altura de la zona vacía de arriba. `YADJ` corrige la Y de los sprites. La imagen queda dos líneas más arriba que en los demás niveles.
- La pantalla de caracteres (`$6000`) se rehace en cada avance de un carácter: con ella chocan los disparos y la nave.
- `test/lists.py` compara las dos cosas, el dibujo y esa pantalla, con los datos del disco.

El motor llama a tres saltos en RAM (`SCROLLV`, `VIEWV`, `BEFOREV`) que en el nivel 3 llevan a esta rutina.

## Reparto de bancos

| Bancos | Contenido |
|---|---|
| 4L a 4L+3 | Nivel L (0-7) |
| 10 | Datos del nivel 3 y, en la primera parte, las tiras del nivel 8 (su sitio lo ocupa el banco fijo) |
| 11 | Tiras del nivel 3 (`$8000`), reproductor (`$A000`), título y final (`$A400`-`$B7FF`) |

La música va en los huecos de todos los bancos. El conversor los encuentra montando cada banco con dos rellenos distintos: lo que
cambia está libre. Una voz puede seguir en otro banco (`$E0` + banco, dirección). Los datos se leen con una rutina de 22 bytes en RAM.

## Velocidad

- El bucle descartaba pasos si una imagen tardaba más de dos cuadros; ahora admite cuatro.
- Los sprites se escriben por zonas. En los jefes, los cinco de cada fila van juntos (`src/sprites.s`).

Pasos del juego por cada 300 cuadros (lo correcto son 250): 248-251 en todos los niveles, salvo en el jefe 1 (219-247).
Imágenes distintas por segundo (máximo 50): casi siempre 35-50, con bajadas a 27-30 cuando hay muchos enemigos; 22-30 con los
jefes 4, 5 y 8; unas 15 con el jefe 1 mientras se mueve. Medido en MAME.

## Título, fin de partida y final

`src/screens.s`, en modo de 320 puntos y sin interrupciones. El final es el "LEVEL 09" del disco: su texto, sus letras, sus ocho naves
y su música. Se omite la línea que firma el grupo que copió el disco. El C64 no tiene logotipo en el disco, solo un menú de texto:
el título es nuevo, hecho con las letras del final. No tiene música, porque la del disco no la trae.

`PAUSE` de la consola para y reanuda el juego; la música sigue.
