"""Where every part of the original program goes and which operands change.  See docs/03."""
import reasm
from reasm import Item

# ---------------------------------------------------------------- RAM
SCREEN, COLOUR, PANEL, ATTR = 0x6000, 0x6300, 0x6600, 0x6700
SAVE = 0x1D00                           # 192 bytes: background saved under the explosions (C64: $0100)
DUMMY = 0x27FF
SHADOW = 0x1DD0                         # $D000-$D030; sprite pointers in the 8 bytes before
JOY, KEY = 0x1E01, 0x1E02
# variables that live between the routines of the original, moved to RAM one after another from $1800
VARS = [(0x977, 0x978), (0xb5d, 0xb64), (0x1190, 0x1192), (0x1fd8, 0x1ff1), (0x242f, 0x247d), (0x26d0, 0x26d2), (0x26d6, 0x26d7),
        (0x2805, 0x2821), (0x2fc2, 0x2fc8), (0x2fd2, 0x2fdb), (0x3079, 0x307d), (0x32c8, 0x32ca), (0x3384, 0x3397), (0x33f1, 0x33f3),
        (0x3413, 0x3414), (0x36a7, 0x36ab), (0x3d73, 0x3d74), (0x3ed5, 0x3ef0), (0x40aa, 0x40d1), (0x428c, 0x4297), (0x429d, 0x429e),
        (0x4791, 0x47a1), (0x4c4f, 0x4c79), (0x4c85, 0x4c93), (0x4eac, 0x4eb7), (0x5111, 0x5112), (0x56cc, 0x56cf), (0x58e9, 0x5902),
        (0x5d98, 0x5db1)]
VARBASE = 0x1800
VARMAP = []
_p = VARBASE
for _a, _b in VARS:
    VARMAP.append((_a, _b, _p))
    _p += _b - _a
VAREND = _p
LEVELVARS = VAREND                      # 48 bytes for the routines of the level
STUBS = VAREND + 48                       # instructions with a variable operand, up to $1B00


def zp(v):
    if v >= 0x40 and v != 0x40:
        return v
    if 0x23 <= v <= 0x34:
        return v + 0xC3
    if v in (0x3f, 0x40):
        return v + 0x95
    if 2 <= v <= 7:
        return v + 0xF6                 # $F8-$FD
    if v in (0x39, 0x3a):
        return v + 0x9D                 # $D6-$D7
    if v == 0x0c:
        return 0x40
    return None


def amap(v):
    if v < 0x100:
        return zp(v) if zp(v) is not None else DUMMY
    if 0x100 <= v < 0x1c0:
        return v - 0x100 + SAVE
    if 0x200 <= v < 0x778:
        return v + 0x2000
    for a, b, n in VARMAP:
        if a <= v < b:
            return n + v - a
    if 0xcc00 <= v < 0xcef8:
        return v - 0xcc00 + SCREEN
    if 0xcef8 <= v < 0xcfe8:
        return v - 0xcef8 + PANEL
    if 0xcff8 <= v < 0xd000:
        return v - 0xcff8 + SHADOW - 8
    if 0xd000 <= v < 0xd031:
        return v - 0xd000 + SHADOW
    if v == 0xdc00:
        return JOY
    if v == 0xdc01:
        return KEY
    if v == 0xdc04:
        return 0x284                    # the RIOT timer as random number
    if 0x8d6c <= v < 0x8e6c:
        return ATTR + v - 0x8d6c
    if 0x7ac0 <= v < 0x7e3a:
        return v - 0x7ac0 + 0x9800      # level tables
    if v in (0xd3d3, 0xffff):
        return v
    if 0xc000 <= v:                     # characters, colour RAM and other chips: writing to ROM does nothing
        return 0xFF00
    return None


# ---------------------------------------------------------------- where the code goes
def section(a):
    if 0x1c47 <= a < 0x1fd8 or 0x3b74 <= a < 0x4f80:
        return 'B'
    if 0x4fa8 <= a < 0x6000:
        return 'A'
    return 'F' if a < 0x6300 else 'A'


ROOTS = [0x116c, 0x17fa, 0x17fb, 0x1980, 0x19f6, 0x1a30, 0x1a74, 0x1b61, 0x2498, 0x32cd, 0x33a5, 0x3d74, 0x2821, 0x4fa8, 0x5902, 0x2f2f, 0x319c, 0x31fc, 0x14ff, 0x1425, 0x2f05, 0x0cd5, 0x33fb, 0x57cf,
         0x57f7, 0x4f6c, 0x42fa, 0x47a1, 0x4cb3, 0x4962, 0x49f3, 0x4a83, 0x4b14]
DATA = [(0x0b64, 0x0b6c), (0x1b49, 0x1b61), (0x1bfc, 0x1c0c), (0x206c, 0x2154), (0x23da, 0x242f), (0x247d, 0x2498), (0x26d2, 0x26d6),
        (0x26d7, 0x26e5), (0x2f72, 0x2f8b), (0x2f8b, 0x2fa4), (0x2fa4, 0x2fc2), (0x2fc8, 0x2fd2), (0x2fdb, 0x2ffa), (0x32ca, 0x32cd),
        (0x33f3, 0x33fb), (0x3414, 0x3440), (0x34c0, 0x34fb), (0x3cee, 0x3cfe), (0x3d57, 0x3d73), (0x4297, 0x429d),
        (0x4c79, 0x4c85), (0x4eb7, 0x4ec0), (0x56bd, 0x56cc), (0x13ca, 0x13da)]
STOP = {0x26e5: 'RTS', 0x5e47: 'GAMEOVER', 0x0ebe: 'RTS', 0x6280: 'RTS', 0x6370: 'RTS', 0x6373: 'RTS', 0x6376: 'SOUND', 0x6379: 'MUSIC', 0x637c: 'RTS',
        0x319c: None}
# (first, end, new instructions): parts of the original that are replaced
CUT = [(0x4848, 0x487f, []),            # animation of a character
       (0x1431, 0x145e, []),            # clears sprites $40-$49
       (0x57e0, 0x57f7, 'BOSSCOL'),     # colours of the boss
       (0x22e3, 0x22e6, 'DESTROY'),     # characters of the map that change
       (0x19b1, 0x19b3, 'CREATE'),
       (0x2c10, 0x2c19, 'FORCEROW'),    # row of the Force
       (0x17fb, 0x1809, []),            # enemies against everything: src/collide.s
       (0x1809, 0x180c, 'JMP NEXT'), (0x180c, 0x180f, 'RTS'), (0x180f, 0x1919, []), (0x1919, 0x1980, 'JMP RESUME'),
       (0x19b3, 0x19f6, 'JMP CHARS'),
       (0x57fa, 0x5855, 'RTS')]         # sprites of the boss
# the same for the routines of each level: cuts (character animation), variables, tables, extra entry points,
# tables of addresses in page 3 (moved to page $23) and tables of code addresses (lo, hi, count)
NONE = dict(cuts=[], vars=[], data=[], roots=[], page3=[], words=[], notcode=[])
LEVEL = {
    1: dict(vars=[(0x8651, 0x8654)], data=[(0x8647, 0x8651), (0x8654, 0x8679), (0x99f7, 0x99fd)], page3=[(0x864c, 0x8651)]),
    2: dict(cuts=[(0x947a, 0x94c6, []), (0x9580, 0x9598, []), (0x959d, 0x95ae, []), (0x95bb, 0x95d4, 'RTS')], vars=[(0x95d4, 0x95db)]),
    3: dict(vars=[(0x3ad6, 0x3ae4)]),       # position of the giant ship (src/level3.s)
    4: dict(vars=[(0x94a8, 0x94ae), (0x94b4, 0x94c0)], data=[(0x94ae, 0x94b4), (0x94c0, 0x9550)], roots=[0x9323, 0x93a9, 0x9409],
            words=[(0x94ae, 0x94b1, 3)]),
    5: dict(vars=[(0x845f, 0x8464), (0x8432, 0x8455)], data=[(0x8455, 0x845f), (0x8464, 0x8469)], page3=[(0x845a, 0x845f)],
            notcode=[0x8432]),
    6: dict(cuts=[(0x9298, 0x92db, [])], vars=[(0x9328, 0x932a)]),
    7: dict(cuts=[(0x93c8, 0x93fb, []), (0x9484, 0x9490, 'RTS')], vars=[(0x9490, 0x9494)], data=[(0x9494, 0x949c)]),
    8: dict(cuts=[(0x8258, 0x826f, [])], vars=[(0x82be, 0x82bf), (0x82c4, 0x82c6), (0x82f6, 0x82f8), (0x831c, 0x831e), (0x8324, 0x8326)],
            data=[(0x82b4, 0x82be), (0x82bf, 0x82c4), (0x82c6, 0x82f6), (0x82f8, 0x831c), (0x8326, 0x832f)], page3=[(0x82b9, 0x82be)])}
DELTA = 0x0A                            # level data $7E00-$85FF -> $8800-$8FFF


def build(base, r, n, eng, holes, jumps):
    """r = image with level n.  Returns the Program, laid out"""
    lw = lambda a: r[a] | r[a + 1] << 8
    level_rt = lw(0x13ba + 2 * (n - 1))
    boss_rt = lw(0x7acd)
    roots = list(ROOTS)
    if n in (1, 4):                     # these only move characters
        level_rt = 0x17fa
    if level_rt == 0:
        level_rt = 0x17fa
    if boss_rt:
        roots.append(boss_rt)
    roots.append(level_rt)
    lev = dict(NONE, **LEVEL.get(n, {}))
    roots += lev['roots']
    lmap, _p = [], LEVELVARS
    for a, b in lev['vars']:
        lmap.append((a, b, _p))
        _p += b - a
    assert _p <= STUBS
    ok = lambda a: a not in (0x26e5, 0x5e47, 0x0ebe, 0x6280) and a not in lev['notcode'] and (0x800 <= a < 0x6300 or 0x7e3a <= a < 0x9a00)
    code, xr = reasm.trace(r, roots, ok)
    assert not [a for a in code if a in STOP and STOP[a]]
    inner = {a + k: a for a, q in code.items() for k in range(1, q[2])}
    cut = {}
    cuts = CUT + lev['cuts']
    for a, b, x in cuts:
        for k in range(a, b):
            cut[k] = a
    selfmod = defaultdict(set)
    selfmod[0x2067] = {0x2068, 0x2069}  # table of the level, set by the engine
    for a, (nm, m, l, v) in code.items():
        if l == 3 and nm in reasm.WRITES and v in inner and a not in cut and inner[v] not in cut:
            selfmod[inner[v]].add(v)
    p = reasm.Program(None, None)
    p.level_rt, p.boss_rt = level_rt, boss_rt
    for s in 'FAB':
        p.sections[s] = reasm.Section(holes[s])
    stubaddr, stubs = {}, []
    # the player routine is called through a pointer that the death sequence changes ($0E68)
    p.player = STUBS
    stubaddr[0xe69], stubaddr[0xe6a] = STUBS + 1, STUBS + 2
    q = STUBS + 3
    for a in sorted(selfmod):
        nm, m, l, v = code[a]
        jump = nm in ('JSR', 'JMP')
        stubs.append((a, q))
        for k in range(l):
            stubaddr[a + k] = q + k
        q += l if jump else l + 1
    assert q <= 0x1B00, 'stubs up to %x' % q
    p.ramend = q

    def am(v):
        if v in stubaddr:
            return stubaddr[v]
        s = STOP.get(v)
        if s == 'RTS':
            return p.rts
        if s:
            return eng[s]
        for a, b, t in lmap:
            if a <= v < b:
                return t + v - a
        if v in (0xd04, 0x3685, 0x3686, 0x9487, 0x9488):       # operands in parts that are not used
            return DUMMY
        x = amap(v)
        assert x is not None, 'address %x' % v
        return x
    p.amap = am
    # immediate operands that are addresses
    imm = {}
    order = sorted(code)
    nxt = dict(zip(order, order[1:]))
    for a in order:
        nm, m, l, v = code[a]
        b = nxt.get(a)
        if b is None or b != a + l:
            continue
        nb, mb, lb, vb = code[b]
        if nb == 'ADC' and mb == 'imm' and vb == 0x0c and (nm == 'CLC' and a != 0x4e8a or a == 0x19a5 or a in (0x1997, 0x1999)):
            imm[b] = 3
        if a in (0x31dd,):
            imm.pop(b, None)
        if nb == 'CMP' and mb == 'imm' and vb in (0xcc, 0xce) and nm == 'LDA' and m == 'zp':
            imm[b] = vb - 0xcc + (SCREEN >> 8)
        if nb == 'CMP' and mb == 'imm' and vb in (0xcc, 0xce) and nm == 'LDA' and v == 0x40d0:
            imm[b] = vb - 0xcc + (SCREEN >> 8)
    vals = {0x31ac: ('lo', 0x17fa), 0x31b1: ('hi', 0x17fa), 0x31b6: ('lo', 0x31fc), 0x31bb: ('hi', 0x31fc)}
    chk = {0x31ac: 0xfa, 0x31b1: 0x17, 0x31b6: 0xfc, 0x31bb: 0x31}

    def find(lo, hi, val, tgt, part):
        c = [a for a in order if lo <= a < hi and code[a][:2] == ('LDA', 'imm') and code[a][3] == val]
        assert len(c) == 1, (hex(lo), hex(val), [hex(x) for x in c])
        imm[c[0]] = (part, tgt)
    find(0x31a2, 0x31fc, 0x17, 0x17fa, 'hi')
    find(0x31a8, 0x31b2, 0xfa, 0x17fa, 'lo')
    find(0x31a2, 0x31fc, 0xfc, 0x31fc, 'lo')
    find(0x31a2, 0x31fc, 0x31, 0x31fc, 'hi')
    find(0x14ff, 0x15f0, 0x21, 0x2821, 'lo')
    find(0x14ff, 0x15f0, 0x28, 0x2821, 'hi')
    pp = [a for a in order if 0x1b01 <= a < 0x1b49 and code[a][:2] == ('LDA', 'imm') and code[a][3] in (0x55, 0x1b, 0x5b)]
    assert [code[a][3] for a in pp] == [0x55, 0x1b, 0x5b, 0x1b]
    for a, x in zip(pp, (('lo', 0x1b55), ('hi', 0x1b55), ('lo', 0x1b5b), ('hi', 0x1b5b))):
        imm[a] = x
    pp = [a for a in order if 0x4d0e <= a < 0x4d3a and code[a][:2] == ('LDA', 'imm')]
    for a, w, x in zip(pp, (0xb7, 0x4e), (('lo', 0x4eb7), ('hi', 0x4eb7))):
        assert code[a][3] == w
        imm[a] = x
    fix = [a for a in pp if code[a][3] == 4]
    assert len(fix) == 2
    for a in fix:
        imm[a] = 0x24
    c17 = [a for a in order if 0x3bc0 <= a < 0x3be3 and code[a][:2] == ('CMP', 'imm') and code[a][3] == 0x17]
    assert len(c17) == 1
    imm[c17[0]] = ('hi', 0x17fa)
    p.immcount = len(imm)

    # data: tables of addresses
    words = {}
    for lo, hi, k in ((0x1bfc, 0x1c04, 8), (0x34c0, 0x34c8, 8), (0x23ef, 0x23f6, 7), (0x247d, 0x2483, 6), (0x2489, 0x248f, 6),
                      (0x4c79, 0x4c7d, 4)) + tuple(lev['words']):
        for i in range(k):
            t = r[lo + i] | r[hi + i] << 8
            words[lo + i], words[hi + i] = ('lo', t), ('hi', t)
    for i in range(1, 8):
        t = lw(0x207c + 2 * i)
        if t:
            words[0x207c + 2 * i], words[0x207d + 2 * i] = ('lo', t), ('hi', t)
    for i in range(25):
        words[0x2f72 + i], words[0x2f8b + i] = ('v', (i * 40) & 255), ('v', (i * 40 + SCREEN) >> 8)
    for a, b in lev['page3']:
        for i in range(a, b):
            assert 2 <= r[i] <= 7
            words[i] = ('v', r[i] + 0x20)
    p.words = words

    for s in jumps:
        p.sections[s].items += [Item(None, 'JMP', 'abs', a) for a in jumps[s]]
    p.sections['A'].items.append(Item(None, 'JMP', 'abs', level_rt))
    stubset = dict(stubs)
    stop = [a for a in sorted(code)]
    blocks = {}
    for a, b in DATA + lev['data']:
        blocks[a] = b
    for a in sorted(set(stop) | set(blocks)):
        s = section(a)
        if a in blocks:
            p.add(s, Item(a, data=bytearray(r[a:blocks[a]])))
            continue
        nm, m, l, v = code[a]
        if a in cut:
            it = Item(a, 'NOP', 'imp')
            if a == cut[a]:
                x = [c for c in cuts if c[0] == a][0][2]
                if x == 'RTS':
                    p.add(s, Item(a, 'RTS', 'imp'))
                    continue
                if x:
                    it = Item(a, x[:3] if ' ' in x else 'JSR', 'abs', eng[x.split()[-1]], raw=True)
                    p.add(s, it)
                    continue
                # an empty item, only for the label
                p.add(s, Item(a, data=b''))
            continue
        if a in stubset:
            if nm in ('JSR', 'JMP'):
                p.add(s, Item(a, nm, 'abs', stubset[a], raw=True))
            else:
                p.add(s, Item(a, 'JSR', 'abs', stubset[a], raw=True))
            continue
        if nm == 'STA' and m == 'zp' and v == 0xcf:     # pointer to a table of the level
            p.add(s, Item(a, 'CLC', 'imp'))
            p.sections[s].items += [Item(None, 'ADC', 'imm', DELTA), Item(None, nm, m, v)]
            continue
        if m == 'imm':
            v = imm.get(a, v)
        elif m in reasm.ZPABS and zp(v) is None:
            m = reasm.ZPABS[m]
        p.add(s, Item(a, nm, m, v))
    # JSR to an address given by data runs with an RTS
    p.rtsitem = p.where[0x17fa][0]
    prev = None
    for _ in range(12):                 # p.rts depends on the layout and the layout (sizes) does not depend on p.rts
        p.rts = p.rtsitem.addr or 0xE800
        p.layout()
        if prev == p.rtsitem.addr:
            break
        prev = p.rtsitem.addr
    for a, w in words.items():
        it, k = p.where[a]
        it.data[k] = w[1] if w[0] == 'v' else (p.target(w[1]) >> (8 if w[0] == 'hi' else 0)) & 255
    # RAM image: variables + stubs
    ram = bytearray(p.ramend - VARBASE)
    for a, b, t in VARMAP:
        ram[t - VARBASE:t - VARBASE + b - a] = r[a:b]
    for a, b, t in lmap:
        ram[t - VARBASE:t - VARBASE + b - a] = r[a:b]
    d = p.target(0x17fa)
    for a in (0x2811, 0x2812):
        ram[amap(a) - VARBASE] = d & 255
    for a in (0x2813, 0x2814):
        ram[amap(a) - VARBASE] = d >> 8
    for a, t in stubs:
        nm, m, l, v = code[a]
        it = Item(a, 'JMP' if nm == 'JSR' else nm, 'abs' if m in reasm.ZPABS and zp(v) is None else m, v)
        it.addr = t
        if nm == 'JSR' and v == 0xffff:
            it.v = 0x17fa
        x = p.encode(it)
        if nm not in ('JSR', 'JMP'):
            x += b'\x60'
        ram[t - VARBASE:t - VARBASE + len(x)] = x
    a = p.target(0x2821)
    ram[p.player - VARBASE:p.player - VARBASE + 3] = bytes([0x4c, a & 255, a >> 8])
    p.ram = ram
    p.stubaddr = stubaddr
    # calls between the two switched banks are not possible
    p.cross = []
    for a, (nm, m, l, v) in code.items():
        if v in code and l == 3 or m == 'rel':
            s, t = section(a), section(v)
            if s != t and t != 'F':
                p.cross.append((a, v, s, t))
    p.code = code
    his = [p.target(x) >> 8 for x in (0x17fa, 0x42fa, 0x47a1, 0x4cb3)]
    assert len(set(his)) == 4
    return p


from collections import defaultdict  # noqa: E402
