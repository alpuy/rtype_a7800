"""Graphics of the playable version: palettes, background strips for direct mode and sprite chunks."""
from collections import Counter
import itertools
import random
import charanim
import levels
from levels import ROWS, COLS, WIN, BLANK

LONGEST = 23                            # a run that enters at x = 160-163 must not wrap to the left border
POOL = 1024                             # columns of strips: 4 groups of 256 (8 KB of RAM)
RGB = [0x000000, 0xFFFFFF, 0x813338, 0x75CEC8, 0x8E3C97, 0x56AC4D, 0x2E2C9B, 0xEDF171, 0x8E5029, 0x553800, 0xC46C71, 0x4A4A4A,
       0x7B7B7B, 0xA9FF9F, 0x706DEB, 0xB2B2B2]
word = levels.word


def dist(a, b):
    return sum((((RGB[a] >> s) & 255) - ((RGB[b] >> s) & 255)) ** 2 for s in (0, 8, 16)) ** .5


def choose(weights, n=8):
    """merge the least harmful pair of colour triples until n are left; returns the triples and triple -> number"""
    w, to = dict(weights), {t: t for t in weights}
    while len(w) > n:
        _, a, b = min((w[a] * (sum(map(dist, a, b)) + .5 * dist(a[2], b[2])), a, b) for a in w for b in w if a != b)
        w[b] += w.pop(a)
        for t in to:
            if to[t] == a:
                to[t] = b
    p = sorted(w)
    return p, {t: p.index(to[t]) for t in to}


def used_shapes(r):
    """shapes in the animations of the enemies that the level really launches, and in its boss"""
    types, used = set(), set()
    for p in (word(r, 0x7ad2), word(r, 0x7ad4)):
        while r[p] != 255 and p < 0x8700:
            t = r[p + 1]
            p += 2
            if t < 62:
                types.add(t)
            elif t < 0xfb:
                break
    for t in types:
        p = r[0x7dbe + t] | r[0x7dfc + t] << 8
        for _ in range(20):
            q = word(r, p + 3)
            used |= set(r[q:q + (r[p + 2] & 127) + 1])
            if r[p + 5]:
                break
            p += 6
    if r[0x7aca]:
        q = word(r, 0x7ac9)
        used |= set(r[q:q + 35])
    return types, used


def palettes(r, n, m, ch, col):
    """weights: cells of the map, sprites of the enemies"""
    c1, c2 = r[0x13ca + n - 1] & 15, r[0x13d2 + n - 1] & 15
    w = Counter()
    for c, k in Counter(m).items():
        if col[c] is not None:
            w[c1, c2, col[c]] += k / 20
    types, _ = used_shapes(r)
    for t in types:
        w[15, 11, r[0x7c4a + t] & 15] += 25
    if r[0x7acc]:
        q = word(r, 0x7acb)
        for i in range(35):
            w[15, 11, r[q + i] & 15] += 8
    for c, k in ((1, 200), (14, 400), (7, 60), (2, 30), (8, 20)):       # flash, ship, explosions, Force
        w[15, 11, c] += k
    p, to = choose(w)

    def near(a, b, c):
        return to.get((a, b, c), min(range(8), key=lambda q: sum(map(dist, p[q], (a, b, c))) + dist(p[q][2], c)))
    spal = [near(15, 11, c) for c in range(16)]
    gpal = [min(range(8), key=lambda q: dist(p[q][2], c)) if c < 8 else near(c1, c2, c & 7) for c in range(16)]
    return p, to, spal, gpal, (c1, c2)


def pieces_of(rows, m, glyph):
    out = Counter()
    for y, runs in enumerate(rows):
        x = 0
        for w, q in runs:
            if q != BLANK:
                out[tuple(glyph[c] for c in m[y * COLS + x:y * COLS + x + w])] += 1
            x += w
    return out


class Strips:
    """4 groups of 256 columns; a run can be any part of one group"""

    def __init__(self):
        self.g = [''] * 4

    def find(self, s):
        for k, t in enumerate(self.g):
            p = t.find(s)
            if p >= 0:
                return k * 256 + p

    def add(self, s, limit=256):
        if self.find(s) is not None:
            return True
        best = None
        for k, t in enumerate(self.g):
            o = min(len(s), len(t))
            while o and t[-o:] != s[:o]:
                o -= 1
            if len(t) + len(s) - o <= limit and (best is None or o > best[0]):
                best = o, k
        if best is None:
            return False
        o, k = best
        self.g[k] += s[o:]
        return True


def text(p):
    return ''.join(chr(0x100 + v) for v in p)


ANIM = {1: range(0xAF, 0xC0), 2: [*range(0xB4, 0xC0), *range(0x141, 0x145), *range(0x400, 0x404)], 4: range(0xB3, 0xC0),
        6: range(0x80, 0x90), 7: range(0xA8, 0xC0), 8: range(0xAA, 0xB3)}


def tiles(r, base, n):
    """What the C64 really shows: map of tiles, and their pixels and third colours. Tile = character, +$100 with the second
    set ($E000): lower part of level 1 (the change is in the middle of row 8: +$200) and boss of level 2, which also has
    other colours. $400-$403: four cells of that boss that are animated."""
    m = levels.build_map(r, n)
    ch, col = levels.level_chars(base, r, n)
    pad = [bytes(8)] * 0x304, [None] * 0x304
    ch, col = ch + pad[0], col + pad[1]
    t = list(m)
    anim = set(ANIM.get(n, ()))
    if n in (1, 2):
        ct = 0x8cac if n == 1 else 0x937b
        for c in range(256):
            k = r[ct + c] & 15
            low = r[0xe000 + c * 8:][:8]
            for i, d in ((0x100, low), (0x200, r[0x86ac + c * 8:][:5] + low[5:])):
                ch[i + c] = levels.convert_char(d, k)
                col[i + c] = k & 7 if levels.uses3(ch[i + c]) else None
        for y in range(ROWS):
            for x in range(COLS):
                i = y * COLS + x
                if m[i] not in anim:
                    t[i] += (0 if y < 8 else 0x200 if y == 8 else 0x100) if n == 1 else 0x100 * (x >= 291)
        if n == 2:
            for i in range(4):
                assert t[9 * COLS + 340 + i] == 0x124 + i
                t[9 * COLS + 340 + i] = 0x400 + i
                ch[0x400 + i], col[0x400 + i] = ch[0x124 + i], 0x0E
    if n in (1, 4):                     # stars, not the pattern of the file
        first = ANIM[n][0]
        for c in ANIM[n]:
            col[c] = r[0x8cac + c] & 7
            ch[c] = bytes(0xC0 if (c - first, y) in zip(charanim.STARS, (0, 2, 3, 4, 5, 7)) else 0 for y in range(8))
    return m, t, ch, col, anim


def background(r, base, n):
    chars, m, ch, col, anim = tiles(r, base, n)
    pals, to, spal, gpal, com = palettes(r, n, m, ch, col)
    allp = 255
    mask = []
    same = [q for q, p in enumerate(pals) if p[:2] == com]
    for c in range(len(ch)):
        if col[c] is None:
            mask.append(sum(1 << q for q in same) or allp)
        else:
            mask.append(1 << to.get((*com, col[c]), 0))
    blank = [not any(d) and c not in anim for c, d in enumerate(ch)]
    number, glyph = {}, []              # equal characters are only one, except the animated ones
    for c, d in enumerate(ch):
        glyph.append(number.setdefault((d, c if c in anim else None), len(number)))
    rows = []
    lost = 0
    for y in range(ROWS):
        row = m[y * COLS:(y + 1) * COLS]
        # palette 7 is a real one here: BLANK runs are marked with 99
        a = make(row, blank, mask)
        a, b = limit(row, a, mask)
        rows.append(a)
        lost += b
    want = Counter()
    for y, runs in enumerate(rows):
        x = 0
        for w, q in runs:
            if q != 99:
                want[text(glyph[c] for c in m[y * COLS + x:y * COLS + x + w])] += 1
            x += w
    # the strips: whole runs while they fit, and in any case every pair of neighbours that is possible
    best = None
    singles = sorted({c for s in want for c in s})
    orders = [lambda s: (-want[s] * len(s), s), lambda s: (-len(s), s), lambda s: (-want[s] * len(s) ** .5, s)]
    trials = [(keep, order, cut, split) for keep in (0, 24, 48, 72, 96, 128, 160) for order in orders for cut in (99, 16, 12, 8, 6, 4)
              for split in ((0, 1) if n in (6, 7) else (0,))]
    moving = {glyph[c] for c in anim}
    for keep, order, cut, split in trials:
        st = Strips()
        # long runs may also be cut in parts, which are repeated more often
        parts = Counter()
        for s, k in want.items():
            pieces = [s]
            if split:                   # moving characters apart
                pieces = [''.join(g) for _, g in itertools.groupby(s, lambda v: ord(v) - 0x100 in moving)]
            for s in pieces:
                for i in range(0, len(s), cut):
                    parts[s[i:i + cut]] += k
        full, want = want, parts
        for s in sorted(want, key=order):
            st.add(s, 256 - keep)
        want = full
        if not all(st.add(c) for c in singles):
            continue
        out, count, worst = [], 0, (0, 0)
        for y, runs in enumerate(rows):
            x, line = 0, []
            for w, q in runs:
                if q != 99:
                    s = text(glyph[c] for c in m[y * COLS + x:y * COLS + x + w])
                    i = 0
                    while i < w:
                        k = w - i
                        while st.find(s[i:i + k]) is None:
                            k -= 1
                        line.append((x + i, k, q, st.find(s[i:i + k])))
                        i += k
                x += w
            num, dma = [0] * COLS, [0] * COLS       # per window that starts in column x0
            for a, k, _, _ in line:
                for x0 in range(max(0, a - WIN + 1), min(COLS, a + k + 1)):
                    num[x0] += 1
                    dma[x0] += 9 + 3 * k
            worst = max(worst[0], *num), max(worst[1], *dma)
            out.append(line)
            count += len(line)
        copies = 0
        if n in (6, 7):                 # every copy of a moving character costs code: few of them, if MARIA has time
            copies = sum(ord(v) - 0x100 in moving for t in st.g for v in t)
            copies = (max(0, worst[0] - (20 if n == 7 else 18)), max(0, worst[1] - 345), max(copies, 90))
        if best is None or (copies, worst, count) < best[0]:
            best = (copies, worst, count), st, out
    (_, worst, count), st, out = best
    pool = bytearray(0x2000)
    data = {v: d for (d, _), v in number.items()}
    at = {c: [g * 256 + x for g, t in enumerate(st.g) for x, v in enumerate(t) if ord(v) - 0x100 == glyph[c]] for c in anim}
    for g, t in enumerate(st.g):
        for x, c in enumerate(t):
            for y in range(8):
                pool[g * 0x800 + (7 - y) * 256 + x] = data[ord(c) - 0x100][y]
    return dict(map=chars, tiles=m, ch=ch, at=at, pals=pals, spal=spal, gpal=gpal, runs=out, count=count, worst=worst, pool=pool, lost=lost, com=com,
                cells=sum(map(bool, m)), size=sum(map(len, st.g)))


def make(row, blank, mask):
    out, x, end = [], 0, len(row)
    while x < end:
        e = x
        while e < end and blank[row[e]]:
            e += 1
        if e - x >= 3 or e == end:
            out.append([e - x, 99])
            x = e
            continue
        s, m = x, 255
        while x < end and x - s < LONGEST and m & mask[row[x]]:
            if x > s and x + 3 <= end and all(blank[c] for c in row[x:x + 3]):
                break
            m &= mask[row[x]]
            x += 1
        out.append([x - s, (m & -m).bit_length() - 1])
    return out


def limit(row, runs, mask, most=13):
    """as levels.limit_runs, for direct mode"""
    old = levels.BLANK
    levels.BLANK = 99
    try:
        return levels.limit_runs(row, runs, mask, most, LONGEST)
    finally:
        levels.BLANK = old


# ---------------------------------------------------------------- sprites
def convert_sprite(d):
    """C64 pairs 01 = $D025, 10 = own colour, 11 = $D026 -> 2, 3, 1"""
    t = [sum((0, 2, 3, 1)[b >> q & 3] << q for q in (0, 2, 4, 6)) for b in range(256)]
    return bytes(t[b] for b in d)


def chunks(d):
    d = convert_sprite(d[:63]) + bytes(9)
    return [d[k * 24:k * 24 + 24] for k in range(3)]


class Chunks:
    """3 byte wide pieces of 8 lines in pages with A11 = 0"""

    def __init__(self, pages):
        self.pages, self.at, self.n = pages, {bytes(24): (0, 0)}, 0
        self.holes = []
        self.top = -1                   # place of the last piece that is the top of a drawing

    def add(self, c, top=False):
        """two tops are never side by side by chance: src/sprites.s would join them"""
        if c not in self.at and self.holes:
            self.at[c] = self.holes.pop(0) * 3, self.pages[0]
        if c not in self.at:
            if top:
                self.n += self.top == self.n - 1
                self.top = self.n
            if self.n >= 85 * len(self.pages):
                return False
            self.at[c] = (self.n % 85 * 3, self.pages[self.n // 85])
            self.n += 1
        return True

    def room(self, k):
        """the next k pieces have to be in the same page"""
        if self.n % 85 + k > 85:
            self.n += 85 - self.n % 85

    def wide(self, d, w):
        """8 lines of W bytes: the address"""
        d = [d[y * w:y * w + w].ljust(-(-w // 3) * 3, b'\0') for y in range(8)]
        k = len(d[0]) // 3
        self.room(k)
        assert self.n + k <= 85 * len(self.pages)
        a = self.n % 85 * 3, self.pages[self.n // 85]
        for i in range(k):
            self.at['wide', self.n] = self.n % 85 * 3, self.pages[self.n // 85], b''.join(x[i * 3:i * 3 + 3] for x in d)
            self.n += 1
        return a

    def write(self, buf, base):
        for c, (lo, hi, *x) in self.at.items():
            c = x[0] if x else c        # (wide pieces)
            if hi and hi in self.pages:
                for y in range(8):
                    a = ((hi + 7 - y) << 8) + lo - base
                    buf[a:a + 3] = c[y * 3:y * 3 + 3]


def common_shapes(base):
    s = {0x40 + i: base[0x8e53 + i * 64:][:63] for i in range(64)}
    for i in range(8):                  # the two bits: 10 lines each
        s[0x40 + 184 + i] = base[(base[0x3094 + i] << 8 | base[0x308c + i]):][:30] + bytes(33)
    return s


def boss_rows(r):
    """drawings of the 7 rows of 5 sprites of the boss"""
    a = r[0x7ac9] | r[0x7aca] << 8
    return [[r[a + y + 7 * c] for c in range(5)] for y in range(7)]


WIDE = 0xE0                             # level 5: drawings of whole rows (2 for each one)


def wide_rows(r, shape):
    """boss of level 5: each row is 5 balls that keep their distances; every ball has two drawings. All of them with the first
    one, and all with the second: (width in bytes, 24 lines)"""
    a = r[0x7ac0] | r[0x7ac1] << 8
    out = []
    for y in range(4):
        xs = [r[a + y + 7 * c] for c in range(5)]
        w = (xs[-1] - xs[0]) // 2 + 12
        w = (w + 3) // 4
        for s in (0xB2, 0xB3):
            d = b''.join(chunks(shape[s]))
            img = [[0] * (w * 4) for _ in range(24)]
            for x in reversed(xs):      # the first sprite is over the others
                for q in range(24):
                    for i in range(12):
                        v = d[q * 3 + i // 4] >> (6 - 2 * (i & 3)) & 3
                        if v:
                            img[q][(x - xs[0]) // 2 + i] = v
            out.append((w, bytes(sum(l[i + j] << (6 - 2 * j) for j in range(4)) for l in img for i in range(0, w * 4, 4))))
    return out


def sprites(base, r, end, pages, common, new=(), n=0):
    """returns the table of the 192 shapes (3 x lo, 3 x hi) and the chunks of the level"""
    c = Chunks(pages)
    shapes = {0x80 + i: r[a:a + 63] for i, a in enumerate(range(0xe000, end, 64))}
    shapes.update(new)
    _, used = used_shapes(r)
    used |= set(new)
    if n == 5:
        used.add(0xB3)
    names = [s for s in sorted(shapes) if s in used]
    inside = set(r[0x7e3a:0x8700]) | set(r[0x8700:0x9a00])
    names += [s for s in sorted(shapes) if s not in used and s in inside]
    names += [s for s in sorted(shapes) if s not in names]
    tab = bytearray(192 * 6)
    lost = []
    allc = dict(common.at)
    todo = [(s, d) for s, d in common_shapes(base).items()] + [(s, shapes[s]) for s in names]
    # the pieces of a row of the boss, side by side: src/sprites.s joins them
    every = dict(todo)
    if n == 4:                          # three groups of drawings that move on their own: src/boss4.s knows them by their place
        holes = []
        for g in range(3):
            ss = range(0xAC + 6 * g, 0xB2 + 6 * g)
            assert c.n <= 18 * g
            holes += range(c.n, 18 * g)
            c.n = 18 * g
            w = 3 if g == 0 else 2
            for i in range(0, 6, w):
                for k in range(3):
                    for s in ss[i:i + w]:
                        x = chunks(every[s])[k]
                        if any(x):
                            assert x not in allc
                            c.add(x)
                            allc[x] = c.at[x]
        c.holes = holes + list(range(c.n, 54))
        c.n = 54
    for row in boss_rows(r) if n in (1, 2, 8) else []:
        for k in range(3):
            xs = [x for x in dict.fromkeys(chunks(every[s])[k] for s in row if s in every) if x not in allc]
            c.room(len(xs))
            for x in xs:
                if c.add(x):
                    allc[x] = c.at[x]
    if n == 5:
        for i, (w, d) in enumerate(wide_rows(r, shapes)):
            for k in range(3):
                a = c.wide(d[k * 8 * w:k * 8 * w + 8 * w], w)
                tab[k * 192 + WIDE + i - 0x40], tab[(k + 3) * 192 + WIDE + i - 0x40] = a
    for s, d in todo:
        for k, x in enumerate(chunks(d)):
            if x not in allc:
                if not c.add(x):
                    if s not in lost:
                        lost.append(s)
                    continue
                allc[x] = c.at[x]
            tab[k * 192 + s - 0x40], tab[(k + 3) * 192 + s - 0x40] = allc[x]
    # src/sprites.s only looks at the first piece to join two: where the others are not side by side, the first piece of the
    # second drawing changes places with one that no boss uses
    get = lambda k, i: (tab[(k + 3) * 192 + i], tab[k * 192 + i])
    fits = lambda p, q: p == q == (0, 0) or p[0] == q[0] != 0 and p[1] + 3 == q[1]

    def clashes():
        at = {}
        for i in range(192):
            if get(0, i)[0]:
                at.setdefault(get(0, i), []).append(i)
        return [(j, i) for (h, l), a in at.items() for i in a for j in at.get((h, l + 3), [])
                if not all(fits(get(k, i), get(k, j)) for k in (1, 2))]
    keep = {x for row in boss_rows(r) for s in row if s in every for x in chunks(every[s])}
    others = [x for x in c.at if isinstance(x, bytes) and any(x) and x not in keep]

    def swap(x, y):
        a, b = c.at[x], c.at[y]
        c.at[x], c.at[y] = b, a
        for k in range(576):
            v = tab[k], tab[k + 576]
            if v in (a, b):
                tab[k], tab[k + 576] = b if v == a else a
    bad = clashes()
    dice = random.Random(1)
    for _ in range(200):
        if not bad:
            break
        # either of the two may move (one can be a drawing that all the levels share)
        xs = [x for i in bad[0] for x, a in c.at.items() if a == get(0, i)[::-1]]
        swaps = list(itertools.product(xs, others))
        for x, y in swaps:
            swap(x, y)
            now = clashes()
            if len(now) < len(bad):
                break
            swap(x, y)
        else:                           # none is enough: one that is not worse, and again
            x, y = dice.choice(swaps)
            swap(x, y)
            now = clashes()
            if len(now) > len(bad):
                swap(x, y)
                continue
        bad = now
    if bad:
        raise AssertionError('drawing %x would be joined to a wrong one' % (bad[0][0] + 64))
    for s in range(0xAC, 0xBE) if n == 4 else []:
        for k in range(3):
            v = get(k, s - 0x40)
            assert v == (0, 0) or v[0] == c.pages[0] and (s - 0xAC) // 6 == v[1] // 54, hex(s)
    return tab, c, lost, [s for s in lost if s in used]
