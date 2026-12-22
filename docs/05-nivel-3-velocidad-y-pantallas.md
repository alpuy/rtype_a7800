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

(Cifras del hito 4; las actuales están en [06](06-sesenta-imagenes.md).)

- El bucle descartaba pasos si una imagen tardaba más de dos cuadros; ahora admite cuatro.
- Los sprites se escriben por zonas. En los jefes, los cinco de cada fila van juntos (`src/sprites.s`).

Pasos del juego por cada 300 cuadros (lo correcto son 250): 248-251 en todos los niveles, salvo en el jefe 1 (219-247).
- Los jefes 1, 2 y 8 son 35 sprites que casi siempre se desplazan juntos. `src/bosses.s` conserva sus objetos de la imagen
  anterior y solo les cambia la X. `test/bosses.py` comprueba que las listas son las que tocan.

Imágenes distintas por segundo (máximo 50): casi siempre 35-50, con bajadas a 25-30 cuando hay muchos enemigos; 27-29 con el
jefe 1 (14 en el segundo en que entra), 22-28 con los jefes 4 y 5, y 40 con el 8. Medido en MAME.

## Movimiento a saltos

El C64 mueve sprites y fondo de 1 en 1 píxel de los de 320 por línea. La 7800, en el modo que usa el juego, tiene 160: cada salto
es el doble de grande y ocurre la mitad de veces. Eso no se puede quitar. La nave del nivel 3 avanza además muy despacio en el
original: un píxel cada 4-12 pasos del juego.

Sí se podía quitar otro defecto: al dividir la X entre dos, un sprite con X impar cambiaba en un paso distinto que el fondo, y los
cañones bailaban sobre la nave. Ahora un sprite que ha acompañado al fondo en 4 imágenes seguidas se redondea con él; los demás,
con su propia X (hacerlo con todos hace temblar a los que se mueven solos). `test/motion.lua` y `test/motion.py` lo miden.

## Título, fin de partida y final

`src/screens.s`, en modo de 320 puntos y sin interrupciones. El final es el "LEVEL 09" del disco: su texto, sus letras, sus ocho naves
y su música. Se omite la línea que firma el grupo que copió el disco. El C64 no tiene logotipo en el disco, solo un menú de texto:
el título es nuevo, hecho con las letras del final. No tiene música, porque la del disco no la trae.

`PAUSE` de la consola para y reanuda el juego; la música sigue.
