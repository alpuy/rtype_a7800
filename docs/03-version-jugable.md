# Versión jugable

## Código

`tool/gamecode.py` sigue el código original desde sus entradas y `tool/reasm.py` lo vuelve a ensamblar en los huecos
de los bancos. VIC, SID y CIA se sustituyen por variables; las rutinas que tocaban la pantalla llaman al motor.

## Memoria

Cada nivel usa 4 bancos de 16 KB; el banco 31 es fijo en `$C000`.

| Banco | Contenido |
|---|---|
| A | sprites, código de los enemigos, datos del nivel |
| B | los mismos sprites, código de las armas |
| C | mapa por columnas, imagen de la RAM, animación de caracteres (`$AF00`) |
| D | tiras de caracteres (8 KB, van a RAM) y tramos del fondo |
| Fijo | sprites comunes, código común, motor (`$F040`) |

Los gráficos están en páginas con A11 = 0 (DMA con huecos) y el código en los huecos. Los bancos C y D solo se leen en
la NMI, con MARIA parada.

RAM: `$4000` tiras, `$6000` pantalla viva 40 x 19, `$6800` y `$7400` listas, `$1F00` estado de las animaciones.

## Lo que el C64 muestra no es el mapa tal cual

El primer intento dibujaba los caracteres del archivo. El original los cambia:

| Nivel | Qué hace | Rutina |
|---|---|---|
| 1 | Borra `$AF-$BF` y mueve 6 estrellas; desde la columna `$D3` hace aparecer el circuito (`$CA30`) y luego lo borra | `$1224`, `$940A` |
| 1 | Desde la mitad de la fila 8 usa el juego de `$E000`: los mismos caracteres en espejo vertical | `$1066` |
| 2, 6, 7 | Gira grupos de 4 caracteres un píxel cada 3 pasos: paralaje (1) | `$947A`, `$9298`, `$93C8` |
| 2 | Jefe con el juego de `$E000` y la tabla de color `$937B`; 6 fotogramas en dos grupos | `$9443`, `$959F` |
| 4 | Estrellas en `$B3-$BF` | `$134D`, `$918D` |
| 7 | 4 fotogramas en `$A8-$B3` | `$9484` |

(1) En la 7800 el fondo entero gira a la vez y en la misma imagen en la que avanza el escenario: 2 píxeles por cada 3 del
escenario, que es la velocidad media del C64. Así no retrocede nunca (niveles 2 y 7) ni se separan sus filas. En el nivel 6,
donde los dos van en el mismo sentido, el giro cae entre dos avances. Los 16 giros están precalculados en la ROM.
`test/parallax.lua` y `test/parallax.py` lo miden imagen a imagen.

`gfx.tiles` da el mapa que se ve de verdad y `charanim.py` genera, por nivel, el código que cambia todas las copias de
cada carácter en las tiras. Los giros van de 2 en 2 píxeles del C64 (uno de la 7800).

El original guarda el carácter que hay bajo cada disparo y lo repone. Con dos disparos solapados escribe un hueco o el
carácter del mapa (`$1FF1`): solo el hueco debe borrar un tramo.

## Límites medidos (MAME)

- 20 tramos de fondo por fila. El nivel 7 llega justo a 20.
- La animación usa hasta unas 30 líneas de la NMI (nivel 1, estrellas en `$B2`, con 110 copias en las tiras).
- Velocidad: [06](06-sesenta-imagenes.md).

## Pendiente

El sonido y los jefes: [04](04-sonido-y-jefes.md). Nivel 3, velocidad, título y final: [05](05-nivel-3-velocidad-y-pantallas.md).
En el nivel 4 un 15 % de las celdas cambia de color y en el 5 un 6,9 %.
