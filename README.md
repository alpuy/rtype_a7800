# R-Type: Commodore 64 → Atari 7800

Conversor que parte de **tu propia copia** del disco de C64. El repositorio no contiene código,
gráficos ni música del juego.

## Estado: hito 6 (juego completo; gráficos de C64 o de MSX)

| Parte | Estado |
|---|---|
| Extracción del disco (3 compresores) | Hecha |
| Escenarios de los 8 niveles | Hechos: estrellas, circuito, paralaje y segundo juego de caracteres como en el C64 |
| Nave, disparos, Force, enemigos, colisiones, puntos, vidas | Funcionan: es el código original reubicado |
| Jefes (niveles 1, 2, 4, 5 y 8) | Se pueden ganar y dan paso al nivel siguiente |
| Nivel 3 (la nave gigante) | Hecho, con su recorrido en las dos direcciones |
| Título, fin de partida, final y pausa | Hechos |
| Dos jugadores | Hechos, por turnos como en el C64 |
| Música y efectos | Hechos, por POKEY |
| Gráficos y colores de MSX (opcional) | Nave, Force, casi todos los enemigos y la paleta |

Probado solo en MAME, con un jugador automático; no en una consola real.

## Uso

```bash
python3 tool/rtype7800.py R-Type_C64_EN.zip rtype.a78
```

Con los gráficos de la versión de MSX (hace falta también tu copia de esa ROM, en `.rom` o `.zip`):

```bash
python3 tool/rtype7800.py --msx R-Type_C64_EN.zip R-Type_MSX.zip rtype.a78
```

Solo hace falta Python 3. Vale para la edición "Beastie Boys" de 3 discos (`R-TYPE+` y `LEVEL 01`-`09`).
Cartucho: SuperGame de 512 KB con 16 KB de RAM en `$4000` y POKEY en `$0450`. Sin POKEY el juego funciona, pero mudo.

Controles: palanca = mover, botón 1 = disparar (mantener = rayo), botón 2 o SELECT = lanzar o recoger la Force, PAUSE = pausa. En el título, arriba o abajo elige uno o dos jugadores.

## Desarrollo

- `src/game.s`: motor. Tras cambiarlo, añade `--assemble` (requiere `cc65`).
- `test/play.sh`: juega solo en MAME y guarda capturas, estado o memoria.
- `test/lists.py`: compara las listas de fondo de un volcado de memoria con lo que muestra el C64 según sus datos.
- `test/anim.py`: comprueba los caracteres animados de un volcado.
- `test/pokey.lua`, `test/sound.py`: registra lo que recibe el POKEY y lo compara, tick a tick, con la partitura.
- `test/profile.lua`: en qué rutinas se va el tiempo del procesador.
- `src/level3.s`, `tool/ship.py`: la nave gigante. `src/sprites.s`: sprites de los jefes. `src/screens.s`, `tool/screens.py`: título y final.
- `src/bosses.s`, `test/bosses.py`: jefes que se conservan de una imagen a otra, y su prueba. `test/motion.lua`, `test/motion.py`: sprites que tiemblan.
- `src/boss4.s`: lo mismo para el jefe 4, por grupos. `src/collide.s`: colisiones. `src/init.s`, `src/parts.s`: partes del motor en otros bancos. `test/pace.lua`: reparto del tiempo de cada cuadro.
- `src/sound.s`, `tool/music.py`, `tool/pokey.py`: reproductor, lectura del formato musical y conversión.
- `tool/viewer7800.py`, `src/viewer.s`, `test/check.py`: visor de niveles del hito 1 y su prueba píxel a píxel.

Documentos: [análisis del juego](docs/01-analisis-c64.md) , [motor del visor](docs/02-motor-y-plan.md) , [versión jugable](docs/03-version-jugable.md), [sonido y jefes](docs/04-sonido-y-jefes.md), [nivel 3, velocidad y pantallas](docs/05-nivel-3-velocidad-y-pantallas.md), [hacia las 60 imágenes](docs/06-sesenta-imagenes.md), [dos jugadores](docs/07-dos-jugadores.md) y [gráficos de MSX](docs/08-graficos-msx.md).
La técnica general está en [GiannaSis_A7800](https://github.com/alpuy/GiannaSis_A7800).
