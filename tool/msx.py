"""Drawings and colours of the MSX version (your own copy of its 384 KB ROM) in place of the ones of the C64.

Each bank of 16 KB with drawings starts with a table of addresses. An enemy is n characters by rows: first the 8 bytes of
the drawing of each one, then their 8 colours (high = ink, low = paper). They are changed to C64 sprites (12 x 21 double
pixels, 3 colours) before the rest of the conversion."""

INK = [(0, 0, 0), (0, 0, 0), (33, 200, 66), (94, 220, 120), (84, 85, 237), (125, 118, 252), (212, 82, 77), (66, 235, 245), (252, 85, 84),
       (255, 121, 120), (212, 193, 84), (230, 206, 128), (33, 176, 59), (201, 91, 186), (204, 204, 204), (255, 255, 255)]
# nearest colours of the 7800 (NTSC, as MAME shows them)
HW = [0x00, 0x00, 0xC7, 0xCA, 0x86, 0x78, 0x37, 0xAA, 0x38, 0x3A, 0xFB, 0x2D, 0xC5, 0x58, 0x0C, 0x0F]
# palettes: own colour in the C64 -> the MSX colours of the light grey, the dark grey and the own colour
SPRITE = {0: (14, 4, 1), 1: (7, 5, 15), 2: (15, 6, 9), 3: (3, 12, 2), 4: (15, 4, 13), 5: (15, 12, 3), 6: (7, 5, 4), 7: (14, 10, 11), 8: (11, 6, 8),
          9: (11, 6, 10), 10: (15, 6, 9), 11: (14, 4, 5), 12: (5, 6, 9), 13: (15, 12, 3), 14: (15, 4, 14), 15: (15, 5, 14)}
# scenery of the levels with other shared colours: C64 colour -> MSX colour, from the characters of the same level of the MSX
SCENE = {2: {8: 12, 9: 8, 1: 15, 2: 6, 7: 15, 3: 7}, 3: {13: 8, 5: 10, 1: 15}, 5: {12: 11, 9: 8, 1: 15, 2: 6, 7: 10}, 8: {15: 11, 9: 6, 1: 15, 2: 8}}
OTHER = {5: {1: (15, 10, 11), 7: (15, 10, 11)}, 6: {1: (15, 12, 3)}}          # palettes of a level with the usual shared colours
PLAIN = [1, 15, 6, 7, 13, 12, 4, 11, 8, 6, 9, 5, 14, 3, 5, 14]     # one by one, for the scenery with other shared colours
A, B = 0xC000, 0x18000
# level: [(first shape, bank, block, characters per row, mirrored, own colour that will be used)]
COMMON = [(0x4F + i, A, i, 2, False, 8) for i in range(4)] + [(0x53 + i, A, i, 2, True, 8) for i in range(4)] + \
         [(0x57 + i, A, 4 + i, 2, True, 8) for i in range(4)] + [(0x5B, B, 85, 2, False, 14), (0x5C, B, 83, 2, False, 2), (0x5D, B, 82, 2, False, 14)]


def pata(s):
    return [(s, B, 0, 2, 0, 2), (s + 1, B, 1, 2, 0, 2), (s + 2, B, 2, 2, 0, 2), (s + 3, B, 1, 2, 0, 2)]


def cancer(s, t):
    """the one that looks to the right and the one that looks to the left"""
    return [(s + i, B, 12 + i % 2, 3, 0, 2) for i in range(4)] + [(t + i, B, 91 + i % 2, 3, 1, 2) for i in range(4)]


def pow_(s, k):
    return [(s + i, B, 9 + i % 2, 3, 0, 14) for i in range(k)]


def flyer(s, t):
    """white one with a red eye: to the left and to the right"""
    return [(s + i, B, 36 + i % 2, 3, 0, 2) for i in range(3)] + [(t + i, B, 36 + i % 2, 3, 1, 2) for i in range(3)]


LEVEL = {1: pata(0xA0) + cancer(0xA8, 0xAC) + pow_(0xBC, 4) + [(0xC2 + i, B, 36 + i % 2, 3, 0, 2) for i in range(3)]
         + [(0xC8 + i, B, 93 + i % 2, 2, 0, 7) for i in range(4)],
         3: pata(0xB4),
         4: pata(0x80) + flyer(0x90, 0x93) + cancer(0x96, 0x9A) + pow_(0x9E, 4),
         5: flyer(0x94, 0x97),
         6: [(0x80 + i, B, 43 + i, 2, 0, 7) for i in range(5)] + [(0x85 + i, B, 48 + i, 2, 0, 7) for i in range(5)] + cancer(0x8A, 0x8E),
         7: pata(0x80) + flyer(0x84, 0x87) + cancer(0x8A, 0x8E) + pow_(0x92, 4)}
# things that turn: (first shape, how many, bank, blocks, characters per row, own colour). The turn that looks most like each shape
TURN = {1: [(0xA4, 4, B, (3, 4, 5, 6, 7), 2, 7), (0xCC, 16, B, range(74, 82), 2, 12)],
        4: [(0x84, 4, B, (3, 4, 5, 6, 7), 2, 7), (0x88, 8, A, range(40, 48), 2, 7), (0xA4, 8, A, range(9, 17), 2, 7)],
        5: [(0x9A, 8, A, range(32, 40), 2, 14), (0xA2, 8, A, range(9, 17), 2, 7), (0xAA, 8, A, range(24, 32), 2, 7)],
        7: [(0x98, 8, B, (3, 4, 5, 6, 7), 2, 7)],
        8: [(0x80, 24, B, range(53, 61), 3, 5)]}
# big ones: 2 x 2 sprites (top left, bottom left, top right, bottom right)
BIG = {1: [((0xB0, 0xB1, 0xB2, 0xB3), B, 20, 5, 3), ((0xB4, 0xB5, 0xB6, 0xB7), B, 21, 5, 3), ((0xB8, 0xB9, 0xBA, 0xBB), B, 22, 5, 3)]}   # Tabrok
# side by side: 2 x 1 sprites
WIDE = {2: [((0xC0, 0xC1), B, 38, 3, 5, 0), ((0xC2, 0xC3), B, 39, 3, 5, 0), ((0xC4, 0xC5), B, 38, 3, 5, 0),
            ((0xC6, 0xC7), B, 38, 3, 5, 1), ((0xC8, 0xC9), B, 39, 3, 5, 1), ((0xCA, 0xCB), B, 38, 3, 5, 1)]}
# types of enemies whose colour changes
TYPES = {1: {0x0B: 2, 0x0C: 2, 0x0E: 2, 0x10: 2, 0x11: 2, 0x12: 2, **{t: 7 for t in range(0x13, 0x18)}, **{t: 3 for t in range(0x18, 0x1C)},
             **{t: 14 for t in range(6)}, **{t: 12 for t in range(0x20, 0x2C)}},
         4: {9: 2, 10: 2, 11: 2, **{t: 2 for t in range(0x0D, 0x13)}, **{t: 7 for t in range(0x13, 0x21)}},
         5: {**{t: 2 for t in range(0x0A, 0x0E)}, 0x13: 7, 0x14: 7, 0x16: 7, 0x17: 7, 0x19: 7, 0x1A: 7},
         6: {0x0C: 2, 0x0D: 2},
         7: {**{t: 2 for t in range(8, 0x11)}}}


def unzip(data):
    if data[:2] == b'PK':
        import io
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(data))
        return max((z.read(i) for i in z.infolist()), key=len)
    return data


class Rom:
    def __init__(self, data):
        if len(data) != 0x60000:
            raise SystemExit('The MSX ROM must have 384 KB')
        self.r = data

    def image(self, bank, i, w):
        """lines of MSX colours"""
        r = self.r
        lw = lambda a: r[bank + a] | r[bank + a + 1] << 8
        t, low, a = set(), 0xC000, 0
        while 0x8000 + a < low:
            v = lw(a)
            if v:
                t.add(v)
                low = min(low, v)
            a += 2
        t = sorted(t) + [0xC000]
        a, k = bank + t[i] - 0x8000, (t[i + 1] - t[i]) // 16
        h = -(-k // w)
        out = [[0] * (8 * w) for _ in range(8 * h)]
        for c in range(k):
            for y in range(8):
                p, q = r[a + c * 8 + y], r[a + k * 8 + c * 8 + y]
                for x in range(8):
                    v = q >> 4 if p >> (7 - x) & 1 else q & 15
                    out[c // w * 8 + y][c % w * 8 + x] = 0 if v == 1 else v
        return out


def shrink(img, w, h, own):
    """to w x h pixels of the three colours of a sprite: 0, 1 (light), 2 (dark), 3 (own)"""
    d = lambda a, b: sum(k * (x - y) ** 2 for k, x, y in zip((3, 4, 2), INK[a], INK[b]))
    near = [0] + [min((1, 2, 3), key=lambda s: d(c, SPRITE[own][s - 1])) for c in range(1, 16)]
    H, W = len(img), len(img[0])
    out = []
    for y in range(h):
        line = []
        for x in range(w):
            sh = [0.0] * 4
            y0, y1, x0, x1 = y * H / h, (y + 1) * H / h, x * W / w, (x + 1) * W / w
            for b in range(int(y0), min(H, int(y1) + 1)):
                for a in range(int(x0), min(W, int(x1) + 1)):
                    s = max(0, min(b + 1, y1) - max(b, y0)) * max(0, min(a + 1, x1) - max(a, x0))
                    sh[near[img[b][a]]] += s
            t = sum(sh)
            line.append(0 if sh[0] > .58 * t else max((1, 2, 3), key=lambda s: sh[s]))
        out.append(line)
    return out


def sprite(px):
    """12 x 21 -> 63 bytes of a C64 sprite (the pairs are 01 dark, 10 own, 11 light)"""
    code = 0, 3, 1, 2
    return bytes(sum(code[l[b * 4 + i]] << (6 - 2 * i) for i in range(4)) for l in px for b in range(3))


def place(img, own, w, h, W=12, H=21):
    s = shrink(img, w, h, own)
    top, left = (H - h) // 2, (W - w) // 2
    out = [[0] * W for _ in range(H)]
    for y, l in enumerate(s):
        out[top + y][left:left + w] = l
    return out


def small(rom, e):
    s, bank, i, w, mirror, own = e
    img = rom.image(bank, i, w)
    if mirror:
        img = [l[::-1] for l in img]
    return s, sprite(place(img, own, 12, 21 if len(img) > 16 else 18))


def common(rom, base):
    """main program with the drawings that all the levels share"""
    b = bytearray(base)
    for e in COMMON:
        s, d = small(rom, e)
        a = 0x8E53 + (s - 0x40) * 64
        b[a:a + 63] = d
    return bytes(b)


def put(r, s, d):
    r[0xE000 + (s - 0x80) * 64:0xE000 + (s - 0x80) * 64 + 63] = d


def ink(d):
    """how much is drawn in each part of a sprite, with less weight for the details"""
    v = [[bool(d[y * 3 + x // 4] >> (6 - 2 * (x & 3)) & 3) for x in range(12)] for y in range(21)]
    g = [[sum(v[b][a] for b in range(max(0, y - 1), min(21, y + 2)) for a in range(max(0, x - 1), min(12, x + 2))) for x in range(12)] for y in range(21)]
    m = sum(map(sum, g)) / 252
    g = [k - m for l in g for k in l]
    z = sum(k * k for k in g) ** .5 or 1
    return [k / z for k in g]


def level(rom, r, n):
    r = bytearray(r)
    for first, k, bank, blocks, w, own in TURN.get(n, []):
        new = [sprite(place(rom.image(bank, i, w), own, 12, 21 if w > 2 else 18)) for i in blocks]
        weight = [ink(d) for d in new]
        for s in range(first, first + k):
            old = ink(r[0xE000 + (s - 0x80) * 64:][:63])
            put(r, s, new[max(range(len(new)), key=lambda i: sum(map(lambda a, b: a * b, old, weight[i])))])
    for e in LEVEL.get(n, []):
        put(r, *small(rom, e))
    for ss, bank, i, w, own in BIG.get(n, []):
        px = place(rom.image(bank, i, w)[:32], own, 24, 36, 24, 42)
        for k, s in enumerate(ss):
            x, y = k // 2 * 12, k % 2 * 21
            put(r, s, sprite([l[x:x + 12] for l in px[y:y + 21]]))
    for ss, bank, i, w, own, turned in WIDE.get(n, []):
        img = rom.image(bank, i, w)
        px = place(img[::-1] if turned else img, own, 18, 21, 24, 21)
        for k, s in enumerate(ss):
            put(r, s, sprite([l[12 * k:12 * k + 12] for l in px]))
    for t, c in TYPES.get(n, {}).items():
        r[0x7C4A + t] = r[0x7C4A + t] & 0xF0 | c
    return bytes(r)


def colours(triples, n):
    """colour registers of the palettes: triples of C64 colours"""
    out, scene = [], SCENE.get(n, {})
    for a, b, c in triples:
        out += OTHER.get(n, {}).get(c, SPRITE[c]) if (a, b) == (15, 11) else [scene.get(v, PLAIN[v]) for v in (a, b, c)]
    return bytes(HW[v] for v in out)
