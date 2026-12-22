# Dos jugadores

Se elige en el título (arriba, abajo o SELECT). Es por turnos, como en el C64: el original ya lo tenía (`$0978`, `$26E5`, `$3231`).

- Al perder una vida juega el otro. Cada uno conserva puntos, vidas, arma, Force, bits y punto de control.
- Los dos tienen que acabar un nivel antes de pasar al siguiente. Si uno ya lo ha acabado o no tiene vidas, el otro sigue solo.
- El texto `1P` o `2P` del marcador parpadea para decir a quién le toca.
- En el turno del segundo jugador valen los dos mandos: se puede jugar con uno solo.

La decisión de quién sigue al morir es código original reubicado. El final de nivel y el intercambio de las 16 variables de cada jugador están en
`src/init.s` (banco 11). El otro jugador espera en `$73E0`. A diferencia del original, el intercambio se hace al terminar la explosión,
con la imagen apagada.

Pruebas: `PLAYERS=2 test/play.sh` juega alternando y registra el turno; `LUA=players.lua` prueba el título y el segundo mando.
