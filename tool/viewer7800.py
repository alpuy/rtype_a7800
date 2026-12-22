"""R-Type (C64) -> Atari 7800, map viewer (graphics engine with the real levels).

  python3 tool/viewer7800.py R-Type_C64_EN.zip viewer.a78 [--assemble]
"""
import json
import os
import subprocess
import sys
import tempfile
import unpack
import levels

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(HERE, 'viewer.json')
LEVELS = (1, 2, 4, 5, 6, 7, 8)          # level 3 has no map: the game draws the giant ship with code
NTSC = [0x00, 0x0F, 0x44, 0xA9, 0x55, 0xC7, 0x73, 0xEC, 0x35, 0x12, 0x47, 0x04, 0x06, 0xCB, 0x76, 0x09]   # nearest colours


def assemble():
    src = os.path.join(HERE, '..', 'src')
    with tempfile.TemporaryDirectory() as t:
        o, b, lab = (os.path.join(t, x) for x in ('v.o', 'v.bin', 'v.lab'))
        subprocess.run(['ca65', '-g', os.path.join(src, 'viewer.s'), '-o', o], check=True)
        subprocess.run(['ld65', '-C', os.path.join(src, 'viewer.cfg'), o, '-o', b, '-Ln', lab], check=True)
        syms = {}
        for ln in open(lab):
            _, a, n = ln.split()
            if '@' not in n:
                syms[n[1:]] = int(a, 16)
        json.dump(dict(code=open(b, 'rb').read().hex(), symbols=syms), open(ENGINE, 'w'))


def put_chars(bank, page, chars):
    """MARIA wants line 7 in the first page and line 0 in the last one"""
    for c, d in enumerate(chars):
        for y in range(8):
            bank[(page + 7 - y) * 256 + c] = d[y]


def level_bank(base, r, n):
    lv = levels.convert_level(base, r, n)
    b = bytearray(0x4000)
    put_chars(b, 0, lv['chars'])
    b[0x800:0x800 + len(lv['map'])] = lv['map']
    p = 0x3000
    for y, runs in enumerate(lv['rows']):
        b[0x2e00 + y], b[0x2e13 + y] = p & 255, (p >> 8) + 0x80
        for w, q in runs + [[31, levels.BLANK]] * 2:
            b[p] = q << 5 | (32 - w)
            p += 1
    assert p <= 0x4000
    c1, c2 = lv['common']
    cols = []
    for q in range(7):
        cols += [c1, c2, lv['pals'][q] if q < len(lv['pals']) else 0]
    cols += [11, 14, 15]                # ship: sprite multicolours and light blue
    b[0x2e26:0x2e3e] = bytes(NTSC[c] for c in cols)
    end = min(lv['last'] + 1, levels.COLS) - levels.WIN + 1
    b[0x2e3e:0x2e40] = end.to_bytes(2, 'little')
    return b, lv


def fixed_bank(base):
    b = bytearray(0x4000)
    # ship = sprites $44 (above) and $45 (below); 24 lines around the join
    lines = [bytes(base[0x8e53 + s * 64 + y * 3:][:3]) for s in (4, 5) for y in range(21)]
    used = [y for y, d in enumerate(lines) if any(d)]
    top = min(max(used[0], used[-1] - 23), 18)
    assert used[-1] - used[0] < 24
    for y in range(24):
        for x in range(3):
            b[(7 - y % 8) * 256 + y // 8 * 3 + x] = lines[top + y][x]
    # status panel
    scr = base[0x8b63:0x8b63 + 240]
    col = [base[0x5f61 + c] & 15 for c in scr]
    assert max(scr) < 128
    chars = [levels.convert_char(base[0x9d53 + c * 8:][:8], 8) for c in range(128)]
    for c, k in set(zip(scr, col)):
        chars[c] = levels.convert_char(chars[c], k)
    put_chars(b, 0x18, chars)
    pals = sorted({k & 7 for c, k in zip(scr, col) if levels.uses3(chars[c])})
    assert len(pals) <= 8
    mask = [255] * 256
    for c, k in zip(scr, col):
        if levels.uses3(chars[c]):
            mask[c] = 1 << pals.index(k & 7)
    b[0x2900:0x29f0] = scr
    p = 0x1040
    for y in range(6):
        row = scr[y * 40:y * 40 + 40]
        blank = [not any(d) for d in chars] + [True] * 128
        b[0x1000 + y], b[0x1006 + y] = p & 255, 0xC0 + (p >> 8)
        x = 0
        for w, q in levels.make_runs(row, blank, mask, 7):
            if q != levels.BLANK:
                a = 0x2900 + 0xC000 + y * 40 + x
                b[p:p + 5] = bytes([a & 255, 0x60, a >> 8, q << 5 | (32 - w), x * 4])
                p += 5
            x += w
        p += 2
    assert p < 0x1800
    cols = []
    for q in range(8):
        cols += [15, 11, pals[q] if q < len(pals) else 0]
    b[0x100c:0x1024] = bytes(NTSC[c] for c in cols)
    return b


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        raise SystemExit(__doc__)
    if '--assemble' in sys.argv:
        assemble()
    eng = json.load(open(ENGINE))
    files = unpack.load(args[0])
    base = unpack.main_image(files)
    rom = b''
    for n in LEVELS:
        r, _ = unpack.level_image(files, n, base)
        b, lv = level_bank(base, r, n)
        print('level %d: %d columns, DMA max %d cycles, %.1f%% of the cells recoloured'
              % (n, lv['last'] + 1, lv['dma'], 100 * lv['lost'] / lv['cells']))
        rom += b
    f = fixed_bank(base)
    code = bytes.fromhex(eng['code'])
    # engine: $E000-$FFFF, except the panel screen codes
    assert not any(code[0x900:0x9f0]), 'engine too long'
    scr = f[0x2900:0x29f0]
    f[0x2000:0x4000] = code
    f[0x2900:0x29f0] = scr
    rom += f
    assert len(rom) == 0x20000
    h = bytearray(128)
    h[0] = 1
    h[1:17] = b'ATARI7800'.ljust(16, b'\0')
    h[17:49] = b'R-Type (C64) milestone 1'.ljust(32, b'\0')
    h[49:53] = len(rom).to_bytes(4, 'big')
    h[54] = 0x02 | 0x04                 # SuperGame + 16 KB RAM at $4000
    h[55] = 1
    h[100:128] = b'ACTUAL CART DATA STARTS HERE'
    open(args[1], 'wb').write(bytes(h) + rom)


if __name__ == '__main__':
    main()
