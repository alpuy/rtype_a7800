"""Characters that the C64 game changes while it plays: stars, parallax, animated parts of the bosses.

On the 7800 the background characters are in RAM, inside the strips. This module writes, for every level, the 6502
code that repeats the changes on every copy of the character. It lives in bank C with its tables and the engine calls
it from the NMI, once per game step, while MARIA is idle.
"""
ORG = 0xAF00            # +0: step. The state is copied from STATE when a life starts
END = 0xBFD0
STATE = 0xBFD0          # 48 bytes -> RAM
RAM = 0x1F00            # +0: steps done
P = 0xDA                # zero page saved by the NMI (2 bytes)
CONV = [sum(3 << q for q in (0, 2, 4, 6) if b >> q & 3) for b in range(256)]
OPS = dict(lda=0xAD, sta=0x8D, ldaz=0xA5, staz=0x85, ldai=0xA9, ldxi=0xA2, ldyi=0xA0, ldx=0xAE, stx=0x8E, ldy=0xAC, sty=0x8C, ldax=0xBD,
           stax=0x9D, ldyx=0xBC, lsr=0x4E, asl=0x0E, ror=0x6E, rol=0x2E, inc=0xEE, dec=0xCE, decx=0xDE, cmp=0xCD, cmpi=0xC9, cpxi=0xE0,
           cpx=0xEC, sbci=0xE9, sbcx=0xFD, sbc=0xED, adci=0x69, andi=0x29, eori=0x49, ora=0x0D, jmp=0x4C, jsr=0x20, lsra=0x4A, asla=0x0A, tax=0xAA,
           txa=0x8A, tay=0xA8, inx=0xE8, dex=0xCA, sec=0x38, clc=0x18, rts=0x60, staiy=0x91, ldaiy=0xB1, andx=0x3D, oram=0x0D, andm=0x2D,
           beq=0xF0, bne=0xD0, bcc=0x90, bcs=0xB0, bpl=0x10, bmi=0x30, pha=0x48, pla=0x68)
ONE = {'lsra', 'asla', 'tax', 'txa', 'tay', 'inx', 'dex', 'sec', 'clc', 'rts', 'pha', 'pla'}
TWO = {'ldaz', 'staz', 'ldai', 'ldxi', 'ldyi', 'cmpi', 'cpxi', 'sbci', 'adci', 'andi', 'eori', 'staiy', 'ldaiy'}
REL = {'beq', 'bne', 'bcc', 'bcs', 'bpl', 'bmi'}


class Asm:
    def __init__(self):
        self.b, self.lab, self.fix = bytearray(), {}, []

    def __call__(self, op, v=None):
        if op in REL and isinstance(v, int):
            self.b += bytes([OPS[op], v - (ORG + len(self.b) + 2)])
            return
        self.b.append(OPS[op])
        if op in ONE:
            return
        n = 1 if op in TWO or op in REL else 2
        if isinstance(v, str):
            self.fix.append((len(self.b), v, op in REL))
            v = 0
        elif isinstance(v, tuple):
            self.fix.append((len(self.b), v, False))
            v = 0
        self.b += v.to_bytes(n, 'little')

    def far(self, op, v):
        self({'beq': 'bne', 'bcs': 'bcc'}[op], ORG + len(self.b) + 5)
        self('jmp', v)

    def label(self, n):
        self.lab[n] = ORG + len(self.b)

    def table(self, n, d):
        self.label(n)
        self.b += bytes(d)

    def done(self):
        for o, v, rel in self.fix:
            add = 0
            if isinstance(v, tuple):
                v, add = v
            a = self.lab[v] + add
            if rel:
                d = a - (ORG + o + 1)
                assert -128 <= d < 128, v
                self.b[o] = d & 255
            else:
                self.b[o:o + 2] = a.to_bytes(2, 'little')
        return bytes(self.b)


def where(at, c, row):
    return [0x4000 + (s >> 8) * 0x800 + (7 - row) * 256 + (s & 255) for s in at.get(c, ())]


def roll(a, at, groups, right, moving):
    """groups of 4 characters that turn one pixel of the 7800 (two of the C64) every 6 steps"""
    when = [0, 2, 4] if len(groups) == 3 else [0, 1, 3, 4]
    a('lda', moving)
    a.far('beq', 'still')
    a('ldx', RAM + 1)
    a('inx')
    a('cpxi', 6)
    a('bcc', 'ph')
    a('ldxi', 0)
    a.label('ph')
    a('stx', RAM + 1)
    for k, g in enumerate(groups):
        a('cpxi', when[k])
        a('bne', 'n%d' % k)
        a('jsr', 'g%d' % k)
        a('jmp', 'still')
        a.label('n%d' % k)
    a('jmp', 'still')
    for k, g in enumerate(groups):
        a.label('g%d' % k)
        for y in range(8):
            c = [where(at, g + i, y) for i in range(4)]
            if not all(c):
                raise SystemExit('a character of a parallax group is not used')
            o = [0, 1, 2, 3] if right else [3, 2, 1, 0]
            for _ in 0, 1:
                a('lda', c[o[3]][0])
                a('lsra' if right else 'asla')
                for i in o:
                    a('ror' if right else 'rol', c[i][0])
            for p in c:
                if p[1:]:
                    a('lda', p[0])
                    for q in p[1:]:
                        a('sta', q)
        a('rts')
    a.label('still')


def frames(a, name, at, ids, data, end):
    """copies frame X (data[frame][character] = 8 bytes) to the characters IDS when it changes; X = frame"""
    v = RAM + 2 + len(name)
    a('cpx', v)
    a.far('beq', end)
    a('stx', v)
    a('txa')
    for _ in range(3):
        a('asla')
    a('tax')
    for i, c in enumerate(ids):
        if at.get(c):
            for y in range(8):
                a('ldax', (name + str(i), y))
                for q in where(at, c, y):
                    a('sta', q)
    a.label(end)
    return [(name + str(i), b''.join(f[i] for f in data)) for i, c in enumerate(ids) if at.get(c)]


def stars(a, at, first, count, amap, fade):
    """six stars that go to the left on a chain of characters. FADE: pattern (hires) that replaces them later in level 1"""
    ST, CNT, POS, ROW, VAL, LAST = RAM + 1, RAM + 8, RAM + 16, RAM + 24, RAM + 25, RAM + 26
    IDX, RND, BUSY, GRP = RAM + 27, RAM + 28, RAM + 29, RAM + 30
    if fade:
        a('lda', amap(0x202))
        a('cmpi', 0x9A)
        a('bne', 'later')
        a('lda', amap(0x201))
        a('cmpi', 0xD3)
        a('bcs', 'later')
    a('ldai', 2)                        # at most two stars per step: all this has to end before the visible lines
    a('sta', BUSY)
    a('ldxi', 5)
    a.label('star')
    a('stx', ST)
    a('decx', CNT)
    a('bne', 'next')
    a('dec', BUSY)
    a('bpl', 'free')
    a('ldai', 1)                        # in the next step
    a('stax', CNT)
    a('bne', 'next')
    a.label('free')
    a('ldax', 'period')
    a('stax', CNT)
    a('ldax', POS)
    a('bmi', 'next')
    a('ldax', 'rows')
    a('sta', ROW)
    a('ldax', POS)
    a('andi', 3)
    a('bne', 'same')                    # leaves this character
    a('ldax', POS)
    a('lsra')
    a('lsra')
    a('tax')
    a('ldai', 0)
    a('jsr', 'put')
    a('ldx', ST)
    a.label('same')
    a('decx', POS)
    a('bpl', 'show')
    if fade:
        a('lda', amap(0x201))
        a('cmpi', 0x96)
        a('bcs', 'next')                # negative: no more star
    a('ldai', count * 4 - 1)
    a('stax', POS)
    a.label('show')
    a('ldax', POS)
    a('pha')
    a('andi', 3)
    a('tax')
    a('ldax', 'dot')
    a('sta', VAL)
    a('pla')
    a('lsra')
    a('lsra')
    a('tax')
    a('lda', VAL)
    a('jsr', 'put')
    a.label('next')
    a('ldx', ST)
    a('dex')
    a('bpl', 'star')
    a('rts')
    if fade:
        a.label('later')
        a('ldx', IDX)
        a('inx')
        a('cpxi', count * 8)
        a('bcc', 'in')
        a('ldxi', 0)
        a.label('in')
        a('stx', IDX)
        a('lda', RND)                   # random byte
        a('asla')
        a('bcc', 'r')
        a('eori', 0x1D)
        a.label('r')
        a('sta', RND)
        a('lda', RND)
        a('clc')
        a('adci', 0x3B)
        a('sta', RND)
        a('txa')
        a('andi', 7)
        a('sta', ROW)
        a('txa')
        a('lsra')
        a('lsra')
        a('lsra')
        a('sta', ST)
        a('asla')                       # current value, from the first copy
        a('asla')
        a('tax')
        a('ldax', 'from')
        a('tax')
        a('ldax', 'lo')
        a('staz', P)
        a('ldax', 'hi')
        a('sec')
        a('sbc', ROW)
        a('staz', P + 1)
        a('ldyi', 0)
        a('ldaiy', P)
        a('sta', VAL)
        a('ldx', IDX)
        a('lda', amap(0x202))
        a('cmpi', 0x9A)
        a('beq', 'more')
        a('lda', amap(0x201))
        a('cmpi', 0x5E)
        a('bcc', 'more')
        a('cmpi', 0xB0)
        a.far('bcs', 'end')
        a('lda', RND)                   # the pattern goes away
        a('andi', 0x55)
        a('tax')
        a('ldax', 'conv')
        a('andm', VAL)
        a('jmp', 'new')
        a.label('more')
        a('lda', RND)
        a('andx', 'pattern')
        a('tax')
        a('ldax', 'conv')
        a('oram', VAL)
        a.label('new')
        a('ldx', ST)
    # A -> line ROW of character X
    a.label('put')
    a('sta', VAL)
    a('txa')
    a('asla')
    a('asla')
    a('sta', GRP)
    a('ldai', 0)
    a('staz', P)
    for g in range(4):                  # the copies are in order of page group
        a('ldx', GRP)
        a('ldax', ('from', g + 1))
        a('sta', LAST)
        a('ldax', ('from', g))
        a('cmp', LAST)
        a('beq', 'skip%d' % g)
        a('tax')
        a('ldai', 0x47 + 8 * g)
        a('sec')
        a('sbc', ROW)
        a('staz', P + 1)
        a('lda', VAL)
        a.label('copy%d' % g)
        a('ldyx', 'lo')
        a('staiy', P)
        a('inx')
        a('cpx', LAST)
        a('bne', 'copy%d' % g)
        a.label('skip%d' % g)
    a.label('end')
    a('rts')
    lo, hi, start = [], [], []
    for i in range(count):
        for g in range(4):
            start.append(len(lo))
            for s in at.get(first + i, ()):
                if s >> 8 == g:
                    lo.append(s & 255)
                    hi.append(0x47 + g * 8)
    start.append(len(lo))
    assert len(lo) < 256
    a.table('from', start)
    a.table('lo', lo)
    a.table('hi', hi)
    a.table('period', [2 * v for v in (7, 4, 3, 5, 6, 2)])
    a.table('rows', (0, 2, 3, 4, 5, 7))
    a.table('dot', (0xC0, 0x30, 0x0C, 0x03))
    if fade:
        a.table('pattern', fade)
        a.table('conv', CONV)


STARS = (3, 7, 10, 4, 6, 8)             # characters where they start


def star_state():
    s = bytearray(48)
    s[8:14] = bytes(2 * v for v in (7, 4, 3, 5, 6, 2))
    s[16:22] = bytes(4 * v for v in STARS)
    s[28] = 0xA7
    return s


def build(n, r, base, at, amap, convert):
    """at: character -> places in the strips. Returns (code, state)"""
    a, data, state = Asm(), [], bytearray(48)
    if n in (1, 4):
        state = star_state()
        first = 0xAF if n == 1 else 0xB3
        stars(a, at, first, 0xC0 - first, amap, bytes(base[0x9f83:0x9f83 + 0x88]) if n == 1 else None)
    elif n in (2, 6, 7):
        roll(a, at, [0x80, 0x84, 0x88, 0x8C] if n == 6 else [0xB4, 0xB8, 0xBC], n != 6, amap(0x221))
        if n == 7:                      # the door of the boss
            state[3] = 0
            a('ldx', amap(0x9492))
            a('beq', 'f0')
            a('dex')
            a.label('f0')
            f = [r[0x9494 + i] | r[0x9498 + i] << 8 for i in range(4)]
            data = frames(a, 'a', at, [0xA8 + i for i in range(12)],
                          [[convert(r[p + 8 * i:p + 8 * i + 8], r[0x8cac + 0xA8 + i]) for i in range(12)] for p in f], 'enda')
        if n == 2:
            a('ldx', amap(0x95d7))
            a('dex')
            a('bpl', 'f0')
            a('ldxi', 5)
            a.label('f0')
            ids = [0x400 + i for i in range(4)] + [0x141 + i for i in range(4)]
            f = []
            for k in range(6):
                p, q = r[0x95db + k] | r[0x95e1 + k] << 8, r[0x95e7 + k] | r[0x95ed + k] << 8
                f.append([convert(r[(p if i < 4 else q) + 8 * (i & 3):][:8], r[0x937b + (0x24 if i < 4 else 0x3D) + i]) for i in range(8)])
            state[3] = 5
            # four cells of the screen change too: their characters go up 36 by 36 (X = how many times)
            a('stx', RAM + 6)
            a('lda', 0x6000 + 9 * 40 + 17)
            a('ldxi', 0)
            a.label('d')
            a('cmpi', 0x24 + 0x24)
            a('bcc', 'e')
            a('sec')
            a('sbci', 0x24)
            a('inx')
            a('bne', 'd')
            a.label('e')
            a('cpxi', 6)
            a.far('bcs', 'end')
            a('cpxi', 0)
            a.far('beq', 'e0')
            g = [[convert(r[0xE000 + 8 * (0x24 * (k + 1) + i):][:8], 0x0E if k else r[0x937b + 0x24 + i]) for i in range(4)] for k in range(6)]
            data = frames(a, 'bb', at, [0x400 + i for i in range(4)], g, 'end')
            a('rts')
            a.label('e0')
            a('lda', RAM + 4)
            a('beq', 'e1')
            a('ldai', 0)
            a('sta', RAM + 4)
            a('ldai', 255)              # back to the first characters
            a('sta', RAM + 3)
            a.label('e1')
            a('ldx', RAM + 6)
            data += frames(a, 'a', at, ids, f, 'enda')
        a('rts')
    elif n == 8:                        # the mouth of the boss
        a('ldx', amap(0x831d))
        f = [r[0x831e + i] | r[0x8321 + i] << 8 for i in range(3)]
        data = frames(a, 'a', at, [0xAA + i for i in range(9)],
                      [[convert(r[p + 8 * i:p + 8 * i + 8], r[0x8cac + 0xAA + i]) for i in range(9)] for p in f], 'enda')
        state[3] = 255
        a('rts')
    else:
        a('rts')
    for k, d in data:
        a.table(k, d)
    code = a.done()
    assert len(code) <= END - ORG, 'level %d: character animation of %d bytes' % (n, len(code))
    return code, bytes(state)
