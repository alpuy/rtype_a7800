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
           cpx=0xEC, sbci=0xE9, sbcx=0xFD, sbc=0xED, adci=0x69, adcx=0x7D, andi=0x29, eori=0x49, ora=0x0D, jmp=0x4C, jsr=0x20, lsra=0x4A, asla=0x0A, tax=0xAA,
           txa=0x8A, tay=0xA8, inx=0xE8, dex=0xCA, sec=0x38, clc=0x18, rts=0x60, staiy=0x91, ldaiy=0xB1, ldaby=0xB9, adc=0x6D, andx=0x3D, oram=0x0D, andm=0x2D,
           beq=0xF0, bne=0xD0, bcc=0x90, bcs=0xB0, bpl=0x10, bmi=0x30, pha=0x48, pla=0x68)
ONE = {'lsra', 'asla', 'tax', 'txa', 'tay', 'inx', 'dex', 'sec', 'clc', 'rts', 'pha', 'pla'}
TWO = {'ldaz', 'staz', 'ldai', 'ldxi', 'ldyi', 'cmpi', 'cpxi', 'sbci', 'adci', 'andi', 'eori', 'staiy', 'ldaiy'}
REL = {'beq', 'bne', 'bcc', 'bcs', 'bpl', 'bmi'}


class Asm:
    org = ORG

    def __init__(self):
        self.b, self.lab, self.fix = bytearray(), {}, []

    def __call__(self, op, v=None):
        if op in REL and isinstance(v, int):
            self.b += bytes([OPS[op], v - (self.org + len(self.b) + 2)])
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
        self({'beq': 'bne', 'bcs': 'bcc'}[op], self.org + len(self.b) + 5)
        self('jmp', v)

    def label(self, n):
        self.lab[n] = self.org + len(self.b)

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
                d = a - (self.org + o + 1)
                assert -128 <= d < 128, v
                self.b[o] = d & 255
            else:
                self.b[o:o + 2] = a.to_bytes(2, 'little')
        return bytes(self.b)


def where(at, c, row):
    return [0x4000 + (s >> 8) * 0x800 + (7 - row) * 256 + (s & 255) for s in at.get(c, ())]


PREV, ACC, TURN, STEP, DONE, FLAG = RAM + 10, RAM + 11, RAM + 12, RAM + 13, RAM + 14, RAM + 47    # FLAG: 1 in the levels with parallax


def roll(a, at, r, groups, right, shown, bpos):
    """The background of 4 x n characters turns while the ground scrolls: one pixel of the C64 every 3 steps, and the ground one
    every 2. Here all of it turns at once, together with the ground: 2 pixels of the 7800 for every 3 of the ground. So a
    background that turns against the scroll never goes back. TURN = first pixel shown of the 16 that repeat."""
    a('ldai', 0)
    a('sta', DONE)
    a('ldy', shown)
    a('ldaby', bpos)
    a('tay')
    a('sec')
    a('sbc', PREV)
    a('sty', PREV)
    a('cmpi', 8)                        # a life starts
    a('bcs', 'none')
    a('asla')
    a('beq', 'none')
    a('clc')
    a('adc', ACC)
    a('sta', ACC)
    if right:
        a('jmp', 'turn')
    else:                               # in the same direction: the turn goes between two moves of the ground
        a('ldy', RAM)
        a('sty', STEP)
        a('cmpi', 6)
        a('bcs', 'turn')
        a('bcc', 'out')
    a.label('none')
    if not right:
        a('lda', RAM)
        a('sec')
        a('sbc', STEP)
        a('cmpi', 2)
        a('bcs', 'turn')
    a.label('out')
    a('jmp', 'still')
    a.label('turn')
    a('ldx', TURN)
    a('lda', ACC)
    a.label('more')
    a('cmpi', 3)
    a('bcc', 'enough')
    a('sbci', 3)
    a('dex' if right else 'inx')
    a('bcs', 'more')
    a.label('enough')
    a('sta', ACC)
    a('txa')
    a('andi', 15)
    a('cmp', TURN)
    a('beq', 'out')
    a('sta', TURN)
    a('tax')
    a('inc', DONE)
    data = []
    for g in groups:
        for y in range(8):
            c = [where(at, g + i, y) for i in range(4)]
            if not all(c):
                raise SystemExit('a character of a parallax group is not used')
            v = int.from_bytes(bytes(r[g + i][y] for i in range(4)), 'big')
            data.append(('w%x_%d' % (g, y), bytes((v << 2 * (k & 15) | v >> 32 - 2 * (k & 15)) >> 24 & 255 for k in range(28))))
            for i in range(4):
                a('ldax', (data[-1][0], 4 * i))
                for q in c[i]:
                    a('sta', q)
    a('rts')
    a.label('still')
    return data


def frames(a, name, at, ids, data, end):
    """copies frame X (data[frame][character] = 8 bytes) to the characters IDS when it changes; X = frame"""
    v = RAM + 2 + len(name)
    a('cpx', v)
    a.far('beq', end)
    a('stx', v)
    a('inc', DONE)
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


BALLS = 0x1F40          # 8 x, 8 y


def tail(a, amap):
    """level 1: the 8 balls of the tail of the boss turn, one place every two steps, while it is quiet"""
    PH, C = RAM + 31, RAM + 36
    a('lda', amap(0x221))
    a('ora', amap(0x249))
    a('bne', 'notail')
    a('lda', amap(0x8652))
    a('ora', amap(0x8653))
    a('beq', 'notail')
    a('dec', C)
    a('bne', 'notail')
    a('ldai', 2)
    a('sta', C)
    a('ldx', PH)
    a('inx')
    a('cpxi', 48)
    a('bcc', 'ph')
    a('ldxi', 0)
    a.label('ph')
    a('stx', PH)
    a.label('notail')
    a('ldx', PH)
    a('stx', amap(0x0c))
    for i in range(8):
        a('ldax', ('ballx', 48 * i))
        a('sta', BALLS + i)
        a('ldax', ('bally', 48 * i))
        a('sta', BALLS + 8 + i)


# ---- code in bank A, over routines of the original that are not used there: more sprites for the bosses
def extra(n, r, amap, eng):
    """(address in the level image, code, shapes)"""
    e, a = eng['symbols'], Asm()
    if n == 1:
        a.org = 0x8528 + 0xA00
        x, y, m, c = amap(0x3ec) + 3, amap(0x398) + 3, amap(0x40f) + 3, amap(0x3c9) + 3
        a('lda', amap(0x3a6) + 3)
        a('cmpi', 0xF5)
        a('bne', 'out')
        a('ldxi', 7)
        a.label('ball')
        a('stx', e['cnt'])
        a('lda', y)
        a('clc')
        a('adcx', BALLS + 8)
        a('sta', e['ky'])
        a('ldai', 0xFD)
        a('sta', e['kshape'])
        a('lda', c)
        a('sta', e['kpal'])
        a('lda', x)
        a('clc')
        a('adcx', BALLS)
        a('sta', e['kx'])
        a('lda', m)
        a('andi', 8)
        a('bcc', 'nc')
        a('eori', 8)
        a.label('nc')
        a('cmpi', 1)
        a('lda', e['kx'])
        a('jsr', e['sprite'])
        a('ldx', e['cnt'])
        a('dex')
        a('bpl', 'ball')
        a.label('out')
        a('rts')
        g = r[0x997f:0x997f + 20]
        shape = b''.join(bytes([sum(2 << q for q in (0, 2, 4, 6) if g[2 * i] >> (4 + q // 2) & 1),
                                sum(2 << q for q in (0, 2, 4, 6) if g[2 * i] >> (q // 2) & 1), 0]) for i in range(10))
        return 0x8528, 0x8600, a.done(), {0xFD: shape + bytes(33)}
    if n == 8:                          # the thing that it throws: 3 x 3 characters
        a.org = 0x814c + 0xA00
        a('lda', amap(0x8324))
        a('beq', 'out')
        a('lda', amap(0x831d))
        a('clc')
        a('adci', 0xFD)
        a('sta', e['kshape'])
        a('ldai', 50 + 8 * 8)
        a('sta', e['ky'])
        a('ldai', 1)
        a('sta', e['kpal'])
        a('lda', amap(0x8325))
        a('clc')
        a('adci', 1)                    # left column + 3
        a('asla')
        a('asla')
        a('asla')
        a('ora', amap(0x20c))           # carry = X over 255
        a('jmp', e['sprite'])
        a.label('out')
        a('rts')
        swap = [sum((0, 3, 1, 2)[b >> q & 3] << q for q in (0, 2, 4, 6)) for b in range(256)]
        sh = {}
        for f in range(3):
            p = (r[0x831e + f] | r[0x8321 + f] << 8) - 0xC000 + 0x86ac
            order = [r[0x8326 + i] - 0xAA for i in range(9)]
            sh[0xFD + f] = bytes(swap[r[p + 8 * order[y // 8 * 3 + c] + y % 8]] for y in range(21) for c in range(3))
        return 0x814c, 0x82b4, a.done(), sh
    return None


STARS = (3, 7, 10, 4, 6, 8)             # characters where they start


def star_state():
    s = bytearray(48)
    s[8:14] = bytes(2 * v for v in (7, 4, 3, 5, 6, 2))
    s[16:22] = bytes(4 * v for v in STARS)
    s[28] = 0xA7
    s[31], s[36] = 0x1C, 2              # tail of the boss
    return s


def build(n, r, base, at, amap, convert, eng, ch):
    """at: character -> places in the strips, ch: their bytes. Returns (code, state)"""
    a, data, state = Asm(), [], bytearray(48)
    if n in (1, 4):
        state = star_state()
        first = 0xAF if n == 1 else 0xB3
        if n == 1:
            tail(a, amap)
        stars(a, at, first, 0xC0 - first, amap, bytes(base[0x9f83:0x9f83 + 0x88]) if n == 1 else None)
    elif n in (2, 6, 7):
        s = eng['symbols']
        turns = roll(a, at, ch, [0x80, 0x84, 0x88, 0x8C] if n == 6 else [0xB4, 0xB8, 0xBC], n != 6, s['shown'], s['bpos'])
        state[FLAG - RAM] = 1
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
                f.append([convert(r[(p if i < 4 else q) + 8 * (i & 3):][:8], 0x0E if i < 4 else r[0x937b + 0x3D + i]) for i in range(8)])
            state[3] = 5
            data = frames(a, 'a', at, ids, f, 'enda')
        a('rts')
        data = data + turns
    else:
        a('rts')
    if n == 1:
        w = lambda t, i: r[t + i] | r[t + 8 + i] << 8
        data = [('ballx', b''.join(bytes(2 * v for v in r[w(0x95fd, i):][:48]) for i in range(8))),
                ('bally', b''.join(bytes(r[w(0x960d, i):][:48]) for i in range(8)))]
    for k, d in data:
        a.table(k, d)
    code = a.done()
    assert len(code) <= END - ORG, 'level %d: character animation of %d bytes' % (n, len(code))
    x = extra(n, r, amap, eng)
    state = bytearray(state)
    state[32:35] = bytes([0x4C, x[0] & 255, (x[0] >> 8) + 0x0A]) if x else b'\x60\0\0'
    if x:
        assert len(x[2]) <= x[1] - x[0]
    return code, bytes(state), x
