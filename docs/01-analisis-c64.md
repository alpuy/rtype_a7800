# Análisis de R-Type (C64)

Obtenido leyendo el código, sin ejecutarlo. Lo marcado con (?) es una deducción sin comprobar.

## Capas del archivo `R-TYPE+`

| Capa | Compresor | Resultado |
|---|---|---|
| 1 | LZ con tabla de Huffman fija, `$010B` | Intro en `$0801-$D67B` |
| 2 | RLE hacia atrás, marca `$A3 $00 n valor` | Menú de trucos |
| 3 | Copia `$4000` → `$0801` | Juego; el crack salta a `$6500` y de ahí a `$0812` |

La intro intercambia `$4000-$4AE6` con `$10E8-$1BCE` al entrar **y otra vez al salir**: no hay que aplicarlo.

Los archivos `LEVEL 0n` usan otro LZ (cargador en `$6000`): varios bloques seguidos, cada uno con bits
iniciales, inicio y fin. Un bloque puede copiar datos del anterior. Los niveles 1-8 traen `$6370` (sonido
y datos), `$86AC` (caracteres y mapa) y `$E000` (sprites). El 9, el final, solo `$6800-$884F`.

## Memoria

| Rango | Contenido |
|---|---|
| `$0815-$5FFF` | Código y tablas, con automodificación |
| `$6370`, `$6373`, `$6376`, `$6379`, `$637C` | Entradas del módulo de sonido de cada nivel; `$6370` se llama una vez por fotograma |
| `$86AC-$8CAB` | 192 caracteres del nivel (→ `$C000`) |
| `$8CAC-$8DAB` | Color de cada carácter |
| `$8E6C`, `$8ECF` | Punteros (bajo, alto) a los bloques: ancho, alto, caracteres |
| `$9A00-$BFFF` | Mapa montado: 19 filas × 512 columnas |
| `$C600`, `$C800` | 64 caracteres comunes y 128 del panel |
| `$CC00` | Pantalla; el panel empieza en `$CEF8` |
| `$D000-$DFFF` | 64 sprites comunes (en el archivo, `$8E53`) |
| `$E000-$FFFF` | Sprites del nivel, hasta 117 |

## Mapa

`$162F` lo monta con registros de 3 o 5 bytes: bloque (bit 7 = repetido), columna, fila (bit 7 = columna + 256)
y, si se repite, veces en horizontal y vertical. Termina en `$FF`. El nivel 3 no tiene lista: `$12BB`
monta la nave gigante copiando 23 filas de 79 bytes con separación de 130.

## Tablas por nivel

| Dirección | Contenido |
|---|---|
| `$139A` | Rutina de inicio |
| `$13AA` | Lista del mapa |
| `$13BA` | Rutina propia que se llama cada fotograma |
| `$13CA`, `$13D2` | Colores comunes `$D022` y `$D023` |
| `$13DA`, `$13E2` | Fin del nivel (?) |

## Variables

| Dirección | Significado |
|---|---|
| `$0200` | Nivel, desde 0 |
| `$0201-$0202` | Puntero a la última columna visible |
| `$020C` | Scroll fino |
| `$0B5D`, `$0232` | Cambio de partida o de nivel |
| `$7A` | Puntero a la lista de sucesos del nivel (`$7AD2`) (?) |

## Imagen

- Color por carácter, no por posición. Con color menor que 8 el carácter es de alta resolución.
- Sprites 0-2 fijos; la nave son dos apilados, `$44` y `$45`. Los sprites 3-7 se multiplexan en 3 franjas:
  18 en total. Las copias están en `$82-$90` (X), `$91-$9F` (bit 8 de X), `$A0-$AE` (Y), `$AF-$BD` (forma) y `$BE-$CC` (color).
