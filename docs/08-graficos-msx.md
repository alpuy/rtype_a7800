# Gráficos y colores de la versión de MSX

`tool/msx.py` cambia dibujos y paleta por los de la versión de MSX (ROM de 384 KB, tu propia copia). Es opcional: sin
`--msx` el cartucho sale idéntico, byte a byte, al de antes. La lógica, los mapas, las colisiones y la música son los de C64.

## Formato de la ROM

- **Bancos de 16 KB con dibujos** (`$8000`-`$1FFFF`): empiezan con una tabla de direcciones (base `$8000`).
- **Enemigos** (`$C000`, `$18000`, `$1C000`): `n` caracteres por filas; primero los 8 bytes de dibujo de cada uno y después sus
  8 colores (4 bits altos = tinta, bajos = papel).
- **Escenario** (`$8000`, `$10000`, `$14000`): lo mismo, pero dibujos y colores en dos bloques seguidos.
- **Mapas** (`$0000` y `$4000`, cuatro cada uno): una palabra con el tamaño y datos comprimidos. Byte `n` < 128: siguen `n`
  caracteres; si no, el siguiente se repite `(n & 127) + 3` veces. Columnas de 22 caracteres, **de abajo arriba**; `$C3` = vacío.

## Qué se cambia

- Nave, Force, mejoras y los enemigos con equivalente claro. Se reducen a 12 x 21 píxeles dobles y tres colores.
- En lo que gira (bolas, cubos, orugas), cada dibujo de C64 recibe el giro de MSX cuya silueta más se le parece.
- Los colores de enemigos, jefes y escenario de cada nivel, buscando el más próximo de la paleta NTSC de la 7800.

## Qué no

- **Las piezas del escenario** conservan el dibujo de C64. Se probó a sustituirlas en el nivel 1: a la mitad de resolución
  horizontal las de MSX quedaban ilegibles. Tampoco vale su mapa: el recorrido es otro, y de él dependen enemigos y choques.
- **Jefes, explosiones, cañones de la nave gigante** y algunos enemigos de los niveles 2, 3, 5 y 7: dibujo de C64 con colores de MSX.
- Título, fin de partida y final.
