# R-Type: Commodore 64 → Atari 7800

Conversor que parte de **tu propia copia** del disco de C64. El repositorio no contiene código,
gráficos ni música del juego.

## Estado: hito 1 (no es jugable todavía)

| Parte | Estado |
|---|---|
| Extracción del disco (3 compresores) | Hecha: programa, 8 niveles y final |
| Fondos, scroll y panel en MARIA | Hechos en 7 niveles; falta el 3 (la nave gigante) |
| Nave movible | Hecha, sin colisiones |
| Enemigos, disparos, Force, jefes, título | Pendiente |
| Música y efectos | Pendiente: el cartucho es mudo |

## Uso

```bash
python3 tool/rtype7800.py R-Type_C64_EN.zip rtype.a78
```

Solo hace falta Python 3. Vale para la edición "Beastie Boys" de 3 discos (`R-TYPE+` y `LEVEL 01`-`09`).
Cartucho: SuperGame de 128 KB con 16 KB de RAM en `$4000`.

Controles: palanca = mover, botón = scroll rápido, SELECT = nivel siguiente.

## Desarrollo

- `src/viewer.s`: motor. Tras cambiarlo, añade `--assemble` (requiere `cc65`).
- `test/run.sh`: ejecuta la ROM en MAME con un guion de teclas y guarda capturas.
- `test/check.py`: compara capturas de los 7 niveles con el mapa extraído, píxel a píxel.

Documentos: [análisis del juego](docs/01-analisis-c64.md) y [motor y plan](docs/02-motor-y-plan.md).
La técnica general está en [GiannaSis_A7800](https://github.com/alpuy/GiannaSis_A7800).
