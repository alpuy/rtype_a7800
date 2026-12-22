"""bosses.py rom.a78 dump.ram level: are the objects of the boss in the lists the ones that its 35 sprites ask for?
(they are kept from picture to picture, src/bosses.s and src/boss4.s). An object can have several pieces. Not for level 5, whose
rows are drawings made by tool/gfx.py. Only the buffers whose boss has not changed since they were drawn count."""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'tool'))
import gamecode as g
rom, d, n = open(sys.argv[1], 'rb').read()[128:], open(sys.argv[2], 'rb').read(), int(sys.argv[3]) - 1
S = json.load(open(os.path.join(H, '..', 'tool', 'engine.json')))['symbols']
tab = rom[n * 0x10000 + 0x1B80:][:192 * 6]
m = lambda a, i=0: d[g.amap(a) + i]
half = lambda i: ((m(0x3ec, i) >> 1 | (128 if m(0x40f, i % 7) >> (3 + i // 7) & 1 else 0)) - 12) & 255


seen = lambda i: not 160 <= half(i) < 244
GROUP = (0, 0, 0, 1, 1), (0, 0, 0, 1, 1), (0, 0, 0, 1, 1), (2,) * 5, (2,) * 5, (2,) * 5, (2,) * 5       # level 4, row and column
BASE = 1, 22, 10                                                                                       # and first sprite of each


def summary():
    """the one of src/bosses.s and src/boss4.s: two bytes that change when shapes, colours or relative positions do"""
    a = b = c = 0

    def rows(a, b, c, y4):
        for i in range(6, -1, -1):
            if y4:
                c, a = a >> 7, (a << 1 & 255) + m(0x398, i)
                a += c
                c, a = a >> 8, a & 255
            for k in range(5):
                for v in (m(0x3a6, i + 7 * k), m(0x3c9, i + 7 * k)):
                    a += v + c
                    c, a = a >> 8, a & 255
                c, a = a >> 7, (a << 1 | c) & 255
            b += a + c
            c, b = b >> 8, b & 255
        return a, b
    if n == 3:
        for i in (1, 8, 15, 22, 29, 10, 17):
            a = a << 1 | seen(i)
        return rows(a, a, 0, True)
    for i in range(6, -1, -1):
        c, a = a >> 7, a << 1 & 255
        a += m(0x398, i) + c
        c, a = a >> 8, a & 255
        b = a
    for i in (31, 28, 24, 21, 17, 14, 10, 7, 3, 0):
        h = half(i)
        v, c = (h - half(0) & 255, int(h >= half(0))) if seen(i) else (0x7F, 0)
        a += v + c
        c, a = a >> 8, a & 255
        b += a + c
        c, b = b >> 8, b & 255
    return rows(a, b, 1, False)


if not m(0x24c):
    sys.exit('no boss')
bad = 0
for b in (0, 1):
    if not d[S['bosson'] + b]:
        print('buffer', b, 'empty')
        continue
    ref = [d[0x7FEA + 3 * b + k] - half(BASE[k]) for k in range(3)] if n == 3 else [d[0x7FEA + b] - half(0)]
    want = {}
    for i in range(35):
        x, y, s = half(i), m(0x398, i % 7), m(0x3a6, i) - 0x40
        if 160 <= x < 244 or not 0 <= s < 192:
            continue
        for k in range(3):
            lo, hi = tab[k * 192 + s], tab[(k + 3) * 192 + s]
            if not hi:
                continue
            for j in (0, 1):
                z, off = divmod(y - 26 + 8 * k, 8)
                z += j - 3
                if j and not off or k == 2 and j and off < 4 or not 0 <= z < 19 or y < 26:
                    continue
                e = lo, d[S['spal'] + (m(0x3c9, i) & 15)] & 0xE0 | 29, hi + off - 8 * j, (x + ref[GROUP[i % 7][i // 7] if n == 3 else 0]) & 255
                want.setdefault(z, []).append(e)
    wrong = total = 0
    for z in range(19):
        a = 0x6800 + b * 0xC00 + z * 160 + d[0x1FC8 + 19 * b + z]
        have = []
        for i in range(0, d[0x7FC0 + 19 * b + z], 4):
            lo, w, hi, x = d[a + i:a + i + 4]
            total += 1
            have += [(lo + 3 * k, w & 0xE0 | 29, hi, x + 12 * k & 255) for k in range((32 - (w & 31)) // 3)]
        w = want.get(z, [])
        wrong += len(set(have) ^ set(w))
    same = summary() == (d[0x7FE6 + b], d[0x7FE8 + b])
    if same and wrong:
        bad = 1
    print('level', n + 1, 'same boss' if same else 'it has changed', 'buffer', b, 'shown' if b == d[S['shown']] else 'back', total, 'objects,', wrong, 'different')
sys.exit(bad)
