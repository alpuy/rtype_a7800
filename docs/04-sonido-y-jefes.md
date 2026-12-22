# Sonido y jefes

## Sonido

1. `tool/music.py` lee el formato musical del juego (posiciones, patrones, instrumentos y programas de nota, en `$6D40` de
   cada nivel) y da los valores del SID cada 1/50 s.
2. `tool/pokey.py` los pasa a POKEY: envolvente por software, voz 1 en los canales 1+2 unidos (16 bits), voces 2 y 3 en
   los canales 3 y 4. Los efectos toman el canal 4, como en el original toman la voz 3; aquí la voz vuelve en cuanto
   el efecto deja de oírse. No se imitan sincronía, modulación en anillo ni filtro.
3. Todo queda calculado y comprimido en los bancos 8-10 (los del nivel 3). Cada melodía cabe entera en un banco.
4. `src/sound.s` está en la misma dirección de los tres bancos, y por eso puede cambiar de banco mientras se ejecuta.
   Lo llama la NMI con MARIA parada. Peor caso medido: acaba en la línea 34; el juego se dibuja desde la 37.

| Melodía | Uso |
|---|---|
| 0 | Jefe |
| 1 | Fin de partida |
| 2 | Nivel superado: 400 ticks, con la nave volando al centro |
| 3 | Nivel (una distinta para cada uno) |

Los canales 3 y 4 son de 8 bits: por encima de 1 kHz el error de afinación puede pasar del 1,5 %.

## Jefes

| Nivel | Qué hay que saber |
|---|---|
| 1 | Punto débil en una fila que cambia con la cola (`$0416`, tabla `$99F7`). La cola son 8 bolas dibujadas por `EXTRA` |
| 2 | Ojo en la fila 9: 8 impactos (`$95DA`) mientras está abierto. El mapa se para pero su contador sigue |
| 4 | Tres partes, cada una con su vida (`$5DAE`-`$5DB0`) |
| 5 | 192 puntos de vida |
| 8 | Lanza un objeto de 3x3 caracteres; aquí es un sprite de `EXTRA`. Después vuelve el nivel 1: falta el final |

Los niveles 6 y 7 no tienen jefe.

Error del original que aquí rompía la imagen: con la Force por encima de la primera fila, `$2C10` lee fuera de su tabla
y el arma verde escribe en cualquier parte. En el C64 no se nota; aquí caía en los registros de color. `FORCEROW` limita la fila.

`AIM=x:y1:y2 test/play.sh ...` coloca la nave ante el jefe y la mueve entre dos alturas, para ganarle con disparos.
