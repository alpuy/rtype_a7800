"""R-Type (C64) -> Atari 7800

  python3 tool/rtype7800.py R-Type_C64_EN.zip rtype.a78 [--assemble]

--assemble builds src/game.s again (needs ca65/ld65); otherwise tool/engine.json is used.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
import charanim
import gamecode
import gfx
import levels
import pokey
import unpack
from reasm import Item

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
ENGINE = os.path.join(HERE, 'engine.json')
LEVELS = (1, 2, 4, 5, 6, 7, 8)          # level 3 has no map: the game builds the giant ship with code
NTSC = [0x00, 0x0F, 0x44, 0xA9, 0x55, 0xC7, 0x73, 0xEC, 0x35, 0x12, 0x47, 0x04, 0x06, 0xCB, 0x76, 0x09]   # nearest colours
ENTRY = dict(GAMEOVER=0xF040, SOUND=0xF043, MUSIC=0xF046, BOSSCOL=0xF049, DESTROY=0xF04C, CREATE=0xF04F, FORCEROW=0xF052)
# entry points of the original code: jump tables at the start of every section
JUMPS = dict(F=[0x14ff, 0x1425, 0x0cd5, 0x17fb, 0x32cd, 0x33a5, 0x116c, 0x1ff1], A=[0x5902, 0x4fa8, 0x57cf], B=[0x3d74])
BASEOF = dict(F=0xE800, A=0xA800, B=0x8800)


def holes(pools):
    return dict(F=[(0xE800, 0xF040), (0xC800, 0xD000), (0xD800, 0xE000)],
                A=[(0xA800, 0xB000), (0xB800 if pools > 2 else 0xB000, 0xC000)],
                B=[(0x8800, 0x9000), (0xA800, 0xB000), (0xB800, 0xC000)])


def program(base, r, n, pools):
    return gamecode.build(base, r, n, ENTRY, holes(pools), JUMPS)


def write_inc(p, text):
    """addresses for the engine: gXXXX = where the variable of address XXXX is now"""
    out = ['; written by tool/rtype7800.py --assemble']
    for a in sorted(set(re.findall(r'\bg([0-9a-f]{4})\b', text))):
        out.append('g%s=$%04x' % (a, p.amap(int(a, 16))))
    for s, l in JUMPS.items():
        for i, a in enumerate(l):
            out.append('G%04X=$%04x' % (a, BASEOF[s] + 3 * i))
    out.append('LEVELRT=$%04x' % (BASEOF['A'] + 9))
    out.append('G0B64=$%04x' % (BASEOF['F'] + 24))
    out += ['L7AD4=$%04x' % p.amap(0x7ad4), 'L7ACB=$%04x' % p.amap(0x7acb), 'SHAPES=$9B80', 'JOYS=$%04x' % gamecode.JOY, 'KEYS=$%04x' % gamecode.KEY,
            'WEAPON=$%04x' % (p.stubaddr[0x3b99] - 1), 'RESTORE=$%04x' % p.stubaddr[0x2068], 'PLAYER=$%04x' % p.player,
            'LEVELVARS=$%04x' % gamecode.LEVELVARS, 'SHD00=$%04x' % gamecode.SHADOW, 'SPTR=$%04x' % (gamecode.SHADOW - 8)]
    for a in (0x10, 0x15, 0x27):
        out.append('SHD%02X=$%04x' % (a, gamecode.SHADOW + a))
    open(os.path.join(SRC, 'game.inc'), 'w').write('\n'.join(out) + '\n')


def assemble(p):
    text = open(os.path.join(SRC, 'game.s')).read()
    write_inc(p, text)
    with tempfile.TemporaryDirectory() as t:
        o, b, lab = (os.path.join(t, x) for x in ('g.o', 'g.bin', 'g.lab'))
        subprocess.run(['ca65', '-g', 'game.s', '-o', o], check=True, cwd=SRC)
        subprocess.run(['ld65', '-C', 'game.cfg', o, '-o', b, '-Ln', lab], check=True, cwd=SRC)
        syms = {}
        for ln in open(lab):
            _, a, n = ln.split()
            if '@' not in n:
                syms[n[1:]] = int(a, 16)
        for ln in (text + open(os.path.join(SRC, 'game.inc')).read()).split('\n'):
            x = re.match(r'(\w+)=(V\+)?(\$[0-9a-fA-F]+|\d+)\b', ln)       # variables, for the tests
            if x:
                v = int(x[3][1:], 16) if x[3][0] == '$' else int(x[3])
                syms[x[1]] = v + (0x1C00 if x[2] else 0)
        snd = os.path.join(t, 's.bin')
        subprocess.run(['ca65', 'sound.s', '-o', o], check=True, cwd=SRC)
        subprocess.run(['ld65', '-C', 'sound.cfg', o, '-o', snd], check=True, cwd=SRC)
        json.dump(dict(code=open(b, 'rb').read().hex(), sound=open(snd, 'rb').read()[:-1].hex(), symbols=syms), open(ENGINE, 'w'))


def sound(rom, images, code):
    """banks 8-10: the player in all of them, and the tunes shared out"""
    head = 7 * 11 + 1 + 2 * pokey.EFFECTS
    banks = [pokey.Packer(0x8000 + len(code) + head) for _ in range(3)]
    room = 0x4000 - len(code) - head
    # (entry, voices of the tune); the short ones are the same in all the levels
    jobs = [(i, pokey.tune(images[0], i)) for i in range(3)]
    jobs += [(3 + n - 1, pokey.tune(im, 3)) for n, im in zip(LEVELS, images)]
    size = {e: len(pokey.Packer(0).add_tune(t)[1]) for e, t in jobs}
    table = bytearray(head)
    for e, t in sorted(jobs, key=lambda j: -size[j[0]]):
        b = min((i for i in range(3) if len(banks[i].data) + size[e] <= room), key=lambda i: room - len(banks[i].data) - size[e])
        starts, _ = banks[b].forget().add_tune(t)       # (a dictionary for each one: together they pack worse)
        table[7 * e] = 8 + b
        for x, a in enumerate(starts):
            table[7 * e + 1 + 2 * x:7 * e + 3 + 2 * x] = a.to_bytes(2, 'little')
    b = min(range(3), key=lambda i: len(banks[i].data))
    table[77] = 8 + b
    banks[b].forget()
    for i in range(pokey.EFFECTS):
        a = banks[b].stream(pokey.records(pokey.effect(images[0], i), False), b'\xC1')
        table[78 + 2 * i:80 + 2 * i] = a.to_bytes(2, 'little')
    for i, k in enumerate(banks):
        d = code + table + k.data
        assert len(d) <= 0x4000, 'the music does not fit'
        rom[(8 + i) * 0x4000:(8 + i) * 0x4000 + len(d)] = d
    print('sound: %d effects, free %s' % (pokey.EFFECTS, ' '.join(str(room - len(k.data)) for k in banks)))


def put(buf, page, x, data):
    """8 lines of one column: MARIA wants line 7 in the first page"""
    for y in range(8):
        buf[(page + 7 - y) * 256 + x] = data[y]


def panel(base):
    """characters of the status panel, their lists (for $2680) and colours"""
    scr = base[0x8b63:0x8b63 + 240]
    col = [base[0x5f61 + c] & 15 for c in scr]
    chars = [levels.convert_char(base[0x9d53 + c * 8:][:8], 8) for c in range(128)]
    for c, k in set(zip(scr, col)):
        chars[c] = levels.convert_char(chars[c], k)
    pals = sorted({k & 7 for c, k in zip(scr, col) if levels.uses3(chars[c])})
    assert len(pals) <= 7
    mask = [127] * 256
    for c, k in zip(scr, col):
        if levels.uses3(chars[c]):
            mask[c] = 1 << pals.index(k & 7)
    out = bytearray(12)
    for y in range(6):
        row = scr[y * 40:y * 40 + 40]
        a = 0x2680 + len(out)
        out[y], out[6 + y] = a & 255, a >> 8
        x = 0
        for w, q in levels.make_runs(row, [False] * 256, mask, 7):
            a = gamecode.PANEL + y * 40 + x
            out += bytes([a & 255, 0x60, a >> 8, q << 5 | (32 - w), x * 4])
            x += w
        out += b'\0\0'
    assert len(out) <= 0xF0, len(out)
    cols = []
    for q in range(8):
        cols += [15, 11, pals[q] if q < len(pals) else 0]
    return chars, scr, out, bytes(NTSC[c] for c in cols)


def common_chunks(base):
    c = gfx.Chunks([0xC0, 0xD0, 0xE0])
    for s in gfx.common_shapes(base).values():
        for x in gfx.chunks(s):
            assert c.add(x)
    return c


def level(args):
    base, r, rng, n = args
    eng = json.load(open(ENGINE))
    end = max(b for a, b in rng if a >= 0xe000) if isinstance(rng[0], tuple) else rng[2][1]
    bg = gfx.background(r, base, n)
    com = common_chunks(base)
    pages = [0x90, 0xA0, 0xB0]
    new = (charanim.extra(n, r, lambda v: 0, eng) or [{}])[-1]        # shapes drawn by code in the C64
    tab, ch, lost, bad = gfx.sprites(base, r, end, pages, com, new)
    if ch.n <= 172 and n != 1:          # the last pool is free for code
        tab, ch, lost, bad = gfx.sprites(base, r, end, pages[:2], com, new)
    pools = len(ch.pages)
    p = program(base, r, n, pools)
    chars, scr, plist, pcol = panel(base)
    A, B, C, D = (bytearray(0x4000) for _ in range(4))
    # characters: 0-127 panel, 192-255 shots and explosions
    for b in (A, B):
        for c in range(128):
            put(b, 0, c, chars[c])
        for c in range(0xC5, 256):
            d = base[0x8c53 + (c - 192) * 8:][:8]
            colour = 9 if c in (0xC5, 0xCB) or 0xDE <= c < 0xEE else 1
            put(b, 0, c, levels.convert_char(d, colour))
        put(b, 0, 0xC0, levels.convert_char(r[0x86ac + 0xB2 * 8:][:8], r[0x8cac + 0xB2]))      # the green ball of level 4
        ch.write(b, 0x8000)
        b[0x1B80:0x1B80 + len(tab)] = tab
    # data of the level
    A[0x0800:0x1000] = r[0x7e00:0x8600]
    t = bytearray(r[0x7ac0:0x7e3a])
    for a in (0x7ac0, 0x7ac5, 0x7ac7, 0x7ac9, 0x7acb, 0x7ad2, 0x7ad4):
        v = r[a] | r[a + 1] << 8
        if 0x7e00 <= v < 0x8600:
            t[a + 1 - 0x7ac0] += gamecode.DELTA
        else:
            assert a not in (0x7ad2, 0x7ad4), hex(v)
    if p.boss_rt:
        v = p.target(p.boss_rt)
        t[0x7acd - 0x7ac0], t[0x7ace - 0x7ac0] = v & 255, v >> 8
    for a in (0x7d04, 0x7d80, 0x7dfc):
        for i in range(62):
            t[a - 0x7ac0 + i] = (t[a - 0x7ac0 + i] + gamecode.DELTA) & 255
    A[0x1800:0x1800 + len(t)] = t
    p.emit('A', A, 0x8000)
    p.emit('B', B, 0x8000)
    # map by columns
    m = bg['map']
    for x in range(levels.COLS):
        for y in range(levels.ROWS):
            C[x * 19 + y] = m[y * levels.COLS + x]
    C[0x2800:0x2800 + len(p.ram)] = p.ram
    C[0x2B00:0x2C00] = r[0x8d6c:0x8e6c]
    h = bytearray(0x60)
    h[0:24] = bytes(NTSC[c] for q in bg['pals'] for c in q)
    h[24:40] = bytes(q << 5 for q in bg['spal'])
    h[40:56] = bytes(q << 5 for q in bg['gpal'])
    h[56], h[57] = r[0x13da + n - 1], r[0x13e2 + n - 1]
    v = r[0x207c + 2 * (n - 1)] | r[0x207d + 2 * (n - 1)] << 8
    v = p.target(v) if v else 0
    h[58], h[59] = v & 255, v >> 8
    h[60] = gamecode.VARBASE + len(p.ram) - gamecode.LEVELVARS
    h[62:86] = pcol
    C[0x2C00:0x2C60] = h
    C[0x2C60:0x2C60 + len(plist)] = plist
    C[0x2E00:0x2E00 + 240] = scr
    code, state, more = charanim.build(n, r, base, bg['at'], p.amap, levels.convert_char, eng)
    if more:
        A[more[0] - 0x7600:more[0] - 0x7600 + len(more[2])] = more[2]
    C[charanim.ORG - 0x8000:charanim.ORG - 0x8000 + len(code)] = code
    C[charanim.STATE - 0x8000:charanim.STATE - 0x8000 + 48] = state
    # strips and runs
    D[0:0x2000] = bg['pool']
    at = [[] for _ in range(levels.COLS)]
    for y, line in enumerate(bg['runs']):
        for x, w, q, s in line:
            at[x].append(bytes([y, s & 255, 0x40 + (s >> 8) * 8, q << 5 | (32 - w)]))
    s = b''.join(bytes([len(l)]) + b''.join(l) for l in at)
    assert len(s) <= 0x2000, 'runs: %d' % len(s)
    D[0x2000:0x2000 + len(s)] = s
    F = bytearray(0x4000)
    com.write(F, 0xC000)
    p.emit('F', F, 0xC000)
    print('level %d: %d copies of animated characters, %d bytes' % (n, sum(map(len, bg['at'].values())), len(code)))
    info = ('level %d: %d runs, at most %d and %d DMA cycles per line, %.1f%% recoloured, %d sprite pieces, free A %d B %d F %d%s'
            % (n, bg['count'], *bg['worst'], 100 * bg['lost'] / bg['cells'], ch.n, *(p.sections[k].free() for k in 'ABF'),
               ', shapes left out: %d%s' % (len(lost), ' USED: %s' % bad if bad else '') if lost else ''))
    return bytes(A + B + C + D), bytes(F), info


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        raise SystemExit(__doc__)
    only = [int(c) for c in os.environ.get('ONLY', '')] or LEVELS       # for quick tests
    files = unpack.load(args[0])
    base = unpack.main_image(files)
    imgs = {n: unpack.level_image(files, n, base) for n in LEVELS}
    if '--assemble' in sys.argv:
        assemble(program(base, imgs[1][0], 1, 3))
    eng = json.load(open(ENGINE))
    rom = bytearray(0x80000)
    fixed, last = None, b''
    with ProcessPoolExecutor() as ex:
        for n, (b, f, info) in zip(only, ex.map(level, [(base, *imgs[n], n) for n in only])):
            print(info)
            rom[(n - 1) * 0x10000:n * 0x10000 if n < 8 else 0x7C000] = b if n < 8 else b[:0xC000]
            if n == 8:
                last = b[0xC000:]
            assert fixed in (None, f), 'the fixed bank depends on the level'
            fixed = f
    # level 3 is missing: its banks (8-11) hold the strips of level 8, which would fall in the fixed bank
    rom[0x2C000:0x2C000 + len(last)] = last
    f = bytearray(fixed)
    code = bytes.fromhex(eng['code'])
    f[0x3040:0x4000] = code
    rom[0x7C000:0x80000] = f
    sound(rom, [bytes(imgs[n][0]) for n in LEVELS], bytes.fromhex(eng['sound']))
    h = bytearray(128)
    h[0] = 1
    h[1:17] = b'ATARI7800'.ljust(16, b'\0')
    h[17:49] = b'R-Type (C64)'.ljust(32, b'\0')
    h[49:53] = len(rom).to_bytes(4, 'big')
    h[54] = 0x02 | 0x04 | 0x40          # SuperGame + 16 KB RAM at $4000 + POKEY at $0450
    h[55] = 1
    h[100:128] = b'ACTUAL CART DATA STARTS HERE'
    open(args[1], 'wb').write(bytes(h) + rom)


if __name__ == '__main__':
    main()
