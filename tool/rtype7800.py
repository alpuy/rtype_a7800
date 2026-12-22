"""R-Type (C64) -> Atari 7800

  python3 tool/rtype7800.py R-Type_C64_EN.zip rtype.a78 [--assemble]
  python3 tool/rtype7800.py --msx R-Type_C64_EN.zip R-Type_MSX.zip rtype.a78       (drawings and colours of the MSX)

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
import msx
import gfx
import levels
import pokey
import screens
import ship
import unpack
from reasm import Item

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src')
ENGINE = os.path.join(HERE, 'engine.json')
LEVELS = (1, 2, 3, 4, 5, 6, 7, 8)
NTSC = [0x00, 0x0F, 0x44, 0xA9, 0x55, 0xC7, 0x73, 0xEC, 0x35, 0x12, 0x47, 0x04, 0x06, 0xCB, 0x76, 0x09]   # nearest colours
ENTRY = dict(GAMEOVER=0xF040, SOUND=0xF043, MUSIC=0xF046, BOSSCOL=0xF049, DESTROY=0xF04C, CREATE=0xF04F, FORCEROW=0xF052, NEXT=0xDE2B, CHARS=0xDE31, RESUME=0xDE37)
# entry points of the original code: jump tables at the start of every section
JUMPS = dict(F=[0x14ff, 0x1425, 0x0cd5, 0x17fb, 0x32cd, 0x33a5, 0x116c, 0x1ff1, 0x1980, 0x19f6, 0x1a30, 0x1a74, 0x1b61, 0x2498], A=[0x5902, 0x4fa8, 0x57cf], B=[0x3d74])
SOUNDBANK = 11
BOSSES, BOSSLEVELS = 0xBED0, (1, 2, 4, 5, 8)       # src/bosses.s, in bank A
COLLIDE = 0xDE28                        # src/collide.s, in the fixed bank
SPRITES = 0xBE30                        # src/sprites.s, in bank B
BASEOF = dict(F=0xE800, A=0xA800, B=0x8800)


def holes(pools, n=0):
    return dict(F=[(0xE800, 0xF040), (0xC800, 0xD000), (0xD800, COLLIDE)],
                A=[(0xA800, 0xB000), (0xB800 if pools > 2 else 0xB000, ship.ORG if n == 3 else 0xBDD0 if n == 4 else BOSSES if n in BOSSLEVELS else 0xC000)],
                B=[(0x8800, 0x9000), (0xA800, 0xB000), (0xB800, SPRITES)])


def program(base, r, n, pools):
    return gamecode.build(base, r, n, ENTRY, holes(pools, n), JUMPS)


def write_inc(p, text):
    """addresses for the engine: gXXXX = where the variable of address XXXX is now"""
    out = ['; written by tool/rtype7800.py --assemble']
    for a in sorted(set(re.findall(r'\bg([0-9a-f]{4})\b', text))):
        out.append('g%s=$%04x' % (a, p.amap(int(a, 16))))
    for s, l in JUMPS.items():
        for i, a in enumerate(l):
            out.append('G%04X=$%04x' % (a, BASEOF[s] + 3 * i))
    out.append('LEVELRT=$%04x' % (BASEOF['A'] + 9))
    out.append('G2F72=$%04x' % p.target(0x2f72))
    out.append('G0B64=$%04x' % (BASEOF['F'] + 3 * len(JUMPS['F'])))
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
        # level 3 (src/level3.s) uses variables and routines of the engine, and variables of its level
        p3 = program(*assemble.level3, 3, 2)

        def part(name, prog, extra):
            src = open(os.path.join(SRC, name + '.s')).read()
            inc = ['; written by tool/rtype7800.py --assemble']
            own = set(re.findall(r'^\s*(\w+)[=:]', src, re.M))
            for w in sorted(set(re.findall(r'\b[A-Za-z]\w*\b', re.sub(r';.*', '', src)))):
                x = re.fullmatch(r'[vg]([0-9a-f]{4})', w)
                if x:
                    inc.append('%s=$%04x' % (w, prog.amap(int(x[1], 16))))
                elif w in extra or w in syms and w not in own:
                    inc.append('%s=$%04x' % (w, extra.get(w) or syms[w]))
            open(os.path.join(SRC, name + '.inc'), 'w').write('\n'.join(inc) + '\n')
            out = os.path.join(t, 'l.bin')
            subprocess.run(['ca65', name + '.s', '-o', o], check=True, cwd=SRC)
            subprocess.run(['ld65', '-C', name + '.cfg', o, '-o', out], check=True, cwd=SRC)
            x = open(out, 'rb').read()
            # the last byte is the empty DATA of the small parts; the others have full segments and no DATA
            return (x if 'DATA' not in src else x[:-1]).hex()
        l3 = part('level3', p3, {})
        spr = part('sprites', p, dict(SHAPES=0x9B80, MAXZ=160 - 6))
        json.dump(dict(level3=l3, bosses=part('bosses', p, {}), boss4=part('boss4', p, {}), init=part('init', p, {}), parts=part('parts', p, {}), collide=part('collide', p, {}), screens=part('screens', p, dict(BLKLIST=0x1FFE)), sprites=spr, code=open(b, 'rb').read().hex(), sound=open(snd, 'rb').read()[:-1].hex(), symbols=syms), open(ENGINE, 'w'))


def sound(rom, free, images, code, ending, scode):
    """the player, in the second half of bank 11; every voice of a tune and the effects, where there is room"""
    head = 9 * 12 + 3 * pokey.EFFECTS
    at = SOUNDBANK * 0x4000 + 0x2000
    assert all(free[at:at + len(code) + head])
    for i in range(at, at + len(code) + head):
        free[i] = 0
    # the screens
    data, texts, gfx = screens.build(ending, len(scode), NTSC)
    data = bytearray(scode + data)
    data[len(scode) - 2:len(scode)] = (screens.ORG + len(scode) + texts).to_bytes(2, 'little')
    a = SOUNDBANK * 0x4000 + screens.ORG - 0x8000
    assert at + len(code) + head <= a and screens.ORG + len(data) <= 0xB000, 'screens: %x' % (screens.ORG + len(data))
    rom[a:a + len(data)] = data
    free[a:a + 0x1400] = bytes(0x1400)                  # up to $B7FF
    for x, d in gfx.items():
        for y in range(8):
            rom[a + 0xC00 + 256 * (7 - y) + x] = d[y]
    # start of a level
    a = SOUNDBANK * 0x4000 + 0x3800
    x = bytes.fromhex(json.load(open(ENGINE))['init'])
    rom[a:a + len(x)] = x
    free[a:a + len(x)] = bytes(len(x))
    # places: (first, size) inside a bank
    places = []
    for m in re.finditer(rb'\x01{100,}', bytes(free)):
        a, e = m.span()
        while a < e:
            z = min(e, (a // 0x4000 + 1) * 0x4000)
            if z - a >= 100:
                places.append((a, z - a))
            a = z
    k = pokey.Packer(rom, places)
    last = bytearray(images[0])
    last[screens.ENDING:0x8000] = ending[screens.ENDING:0x8000]
    table = bytearray()
    # the short ones are the same in all the levels
    for t in [pokey.tune(images[0], i) for i in range(3)] + [pokey.tune(im, 3) for im in images] + [pokey.tune(last, 0, screens.ENDING)]:
        for x, v in enumerate(t[0]):
            b, a = k.voice(pokey.records(v[:t[1]], x == 0), pokey.records(v[t[1]:], x == 0))
            table += bytes([b, a & 255, a >> 8])
    k.forget()
    for i in range(pokey.EFFECTS):
        b, a = k.once(pokey.records(pokey.effect(images[0], i), False))
        table += bytes([b, a & 255, a >> 8])
    assert len(table) == head
    rom[at:at + len(code) + head] = code + table
    print('sound: %d effects, %d bytes of %d in the holes' % (pokey.EFFECTS, k.used, sum(p[1] for p in places)))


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
        for k, x in enumerate(gfx.chunks(s)):
            assert c.add(x, k == 0)
    return c


def level(args):
    """banks of a level, its part of the fixed one, a message, and 1 for each byte that is not used"""
    a, f, info = level1(args, 0)
    b, _, _ = level1(args, 255)
    return a, f, info, bytes(x != y for x, y in zip(a, b))


def level1(args, fill):
    base, r, rng, n, new_look = args
    eng = json.load(open(ENGINE))
    end = max(b for a, b in rng if a >= 0xe000) if isinstance(rng[0], tuple) else rng[2][1]
    bg = gfx.background(r, base, n)
    com = common_chunks(base)
    pages = [0x90, 0xA0, 0xB0]
    new = (charanim.extra(n, r, lambda v: 0, eng) or [{}])[-1]        # shapes drawn by code in the C64
    tab, ch, lost, bad = gfx.sprites(base, r, end, pages, com, new, n)
    if ch.n <= 172 and n not in (1, 5):          # the last pool is free for code
        tab, ch, lost, bad = gfx.sprites(base, r, end, pages[:2], com, new, n)
    pools = len(ch.pages)
    p = program(base, r, n, pools)
    chars, scr, plist, pcol = panel(base)
    A, B, C, D = (bytearray([fill] * 0x4000) for _ in range(4))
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
    x = bytes.fromhex(eng['parts'])
    for a in (0, 0x100, 0x300, 0x400):
        A[0x380 + a:0x3C0 + a] = x[a:a + 0x40].ljust(0x40, b'\0')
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
    if n in BOSSLEVELS:
        x = bytes.fromhex(eng['boss4' if n == 4 else 'bosses'])
        k = 0xC000 - BOSSES
        A[BOSSES - 0x8000:0x4000] = x[:k]
        A[0x580:0x5C0] = x[k:k + 64]
        if n == 4:
            A[0x3DD0:0x3ED0] = x[k + 64:]
    p.emit('B', B, 0x8000)
    x = bytes.fromhex(eng['sprites'])
    k = 0xC000 - SPRITES
    B[SPRITES - 0x8000:0x4000] = x[:k]
    for a in range(5):
        B[0x380 + 256 * a:0x3C0 + 256 * a] = x[k + 64 * a:k + 64 * a + 64].ljust(64, b'\0')
    # map by columns
    m = bg['map']
    for x in range(levels.COLS if n != 3 else 0):
        for y in range(levels.ROWS):
            C[x * 19 + y] = m[y * levels.COLS + x]
    C[0x2800:0x2800 + len(p.ram)] = p.ram
    C[0x2B00:0x2C00] = r[0x8d6c:0x8e6c]
    h = bytearray(0x60)
    h[0:24] = msx.colours(bg['pals'], n) if new_look else bytes(NTSC[c] for q in bg['pals'] for c in q)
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
    state = bytearray(state)
    if n == 3:
        code3 = bytes.fromhex(eng['level3'])
        data, mixed = ship.data(r, bg, ship.ORG + len(code3))
        assert not mixed, 'characters that behave differently share their drawing'
        code3 += data
        assert ship.ORG + len(code3) <= 0xC000, 'level 3: %d bytes too long' % (ship.ORG + len(code3) - 0xC000)
        A[ship.ORG - 0x8000:ship.ORG - 0x8000 + len(code3)] = code3
        for i in range(3):              # movements
            assert A[0x80 + 256 * i:0xB0 + 256 * i] == bytes([fill] * 48)
            A[0x80 + 256 * i:0xB0 + 256 * i] = r[0x3AE4 + 48 * i:][:48]
        go = ship.ORG + 3, ship.ORG, ship.ORG + 6
    else:
        go = eng['symbols']['scroll'], eng['symbols']['setview'], None
    state[37:46] = b''.join(b'\x4C' + a.to_bytes(2, 'little') if a else b'\x60\0\0' for a in go)
    state[46] = 26
    C[charanim.STATE - 0x8000:charanim.STATE - 0x8000 + 48] = state
    # strips and runs
    D[0:0x2000] = bg['pool']
    at = [[] for _ in range(levels.COLS)]
    for y, line in enumerate(bg['runs'] if n != 3 else []):
        for x, w, q, s in line:
            at[x].append(bytes([y, s & 255, 0x40 + (s >> 8) * 8, q << 5 | (32 - w)]))
    s = b''.join(bytes([len(l)]) + b''.join(l) for l in at)
    assert len(s) <= 0x2000, 'runs: %d' % len(s)
    if n != 3:
        D[0x2000:0x2000 + len(s)] = s
    F = bytearray(0x4000)
    com.write(F, 0xC000)
    p.emit('F', F, 0xC000)
    x = bytes.fromhex(eng['collide'])
    F[COLLIDE - 0xC000:COLLIDE - 0xC000 + len(x)] = x
    print('level %d: %d copies of animated characters, %d bytes' % (n, sum(map(len, bg['at'].values())), len(code)))
    info = ('level %d: %d runs, at most %d and %d DMA cycles per line, %.1f%% recoloured, %d sprite pieces, free A %d B %d F %d%s'
            % (n, bg['count'], *bg['worst'], 100 * bg['lost'] / bg['cells'], ch.n, *(p.sections[k].free() for k in 'ABF'),
               ', shapes left out: %d%s' % (len(lost), ' USED: %s' % bad if bad else '') if lost else ''))
    return bytes(A + B + C + D), bytes(F), info


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    msxrom = None
    if '--msx' in sys.argv and len(args) == 3:
        with open(args.pop(1), 'rb') as f:
            msxrom = msx.Rom(msx.unzip(f.read()))
    if len(args) != 2:
        raise SystemExit(__doc__)
    only = [int(c) for c in os.environ.get('ONLY', '')] or LEVELS       # for quick tests
    files = unpack.load(args[0])
    base = unpack.main_image(files)
    imgs = {n: unpack.level_image(files, n, base) for n in LEVELS}
    if '--assemble' in sys.argv:
        assemble.level3 = base, imgs[3][0]
        assemble(program(base, imgs[1][0], 1, 3))
    eng = json.load(open(ENGINE))
    plainimgs = imgs
    if msxrom:                          # (the assembled engine does not depend on the drawings)
        base = msx.common(msxrom, base)
        imgs = {n: (msx.level(msxrom, imgs[n][0], n), *imgs[n][1:]) for n in imgs}
    rom = bytearray(0x80000)
    free = bytearray(0x80000)
    fixed, last = None, None
    with ProcessPoolExecutor() as ex:
        for n, (b, f, info, un) in zip(only, ex.map(level, [(base, *imgs[n], n, bool(msxrom)) for n in only])):
            print(info)
            z = 0xC000 if n == 8 else 0x10000
            rom[(n - 1) * 0x10000:(n - 1) * 0x10000 + z] = b[:z]
            free[(n - 1) * 0x10000:(n - 1) * 0x10000 + z] = un[:z]
            if n == 8:
                last = b[z:], un[z:]
            assert fixed in (None, f), 'the fixed bank depends on the level'
            fixed = f
    if last:
        # the strips of level 8 would fall in the fixed bank: they go where level 3 has no map
        size = len(last[1].rstrip(b'\1'))
        at = 10 * 0x4000
        assert all(free[at:at + size]), 'no room for the strips of level 8: %x' % size
        rom[at:at + size] = last[0][:size]
        free[at:at + size] = last[1][:size]
    f = bytearray(fixed)
    code = bytes.fromhex(eng['code'])
    f[0x3040:0x4000] = code
    rom[0x7C000:0x80000] = f
    sound(rom, free, [bytes(plainimgs[n][0]) for n in LEVELS], bytes.fromhex(eng['sound']),
          unpack.level_image(files, 9, base)[0], bytes.fromhex(eng['screens']))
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
