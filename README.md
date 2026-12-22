# R-Type: Commodore 64 → Atari 7800

Conversor que parte de **tu propia copia** del disco de C64. El repositorio no contiene código,
gráficos ni música del juego.

## Estado: hito 3 (jefes completos, música y efectos)

| Parte | Estado |
|---|---|
| Extracción del disco (3 compresores) | Hecha |
| Escenarios de 7 niveles | Hechos: estrellas, circuito, paralaje y segundo juego de caracteres como en el C64 |
| Nave, disparos, Force, enemigos, colisiones, puntos, vidas | Funcionan: es el código original reubicado |
| Jefes (niveles 1, 2, 4, 5 y 8) | Se pueden ganar y dan paso al nivel siguiente |
| Nivel 3 (la nave gigante) | Pendiente: se salta |
| Título, final, dos jugadores, pausa | Pendiente |
| Música y efectos | Hechos, por POKEY |

Probado solo en MAME, con un jugador automático; no en una consola real.

## Uso

```bash
python3 tool/rtype7800.py R-Type_C64_EN.zip rtype.a78
```

Solo hace falta Python 3. Vale para la edición "Beastie Boys" de 3 discos (`R-TYPE+` y `LEVEL 01`-`09`).
Cartucho: SuperGame de 512 KB con 16 KB de RAM en `$4000` y POKEY en `$0450`. Sin POKEY el juego funciona, pero mudo.

Controles: palanca = mover, botón 1 = disparar (mantener = rayo), botón 2 o SELECT = lanzar o recoger la Force.

## Desarrollo

- `src/game.s`: motor. Tras cambiarlo, añade `--assemble` (requiere `cc65`).
- `test/play.sh`: juega solo en MAME y guarda capturas, estado o memoria.
- `test/lists.py`: compara las listas de fondo de un volcado de memoria con lo que muestra el C64 según sus datos.
- `test/anim.py`: comprueba los caracteres animados de un volcado.
- `test/pokey.lua`, `test/sound.py`: registra lo que recibe el POKEY y lo compara, tick a tick, con la partitura.
- `src/sound.s`, `tool/music.py`, `tool/pokey.py`: reproductor, lectura del formato musical y conversión.
- `tool/viewer7800.py`, `src/viewer.s`, `test/check.py`: visor de niveles del hito 1 y su prueba píxel a píxel.

Documentos: [análisis del juego](docs/01-analisis-c64.md) , [motor del visor](docs/02-motor-y-plan.md) , [versión jugable](docs/03-version-jugable.md) y [sonido y jefes](docs/04-sonido-y-jefes.md).
La técnica general está en [GiannaSis_A7800](https://github.com/alpuy/GiannaSis_A7800).
