"""Takes the original 6502 code apart and puts it together again at other addresses.

Every instruction is decoded, its operand is mapped to the new address and the code is packed in the free
holes between the graphics. Instructions whose operand is rewritten at run time move to RAM (stubs)."""
from collections import defaultdict
from dis import dis, N, mode, LEN

ENC = {}
for _op in range(256):
    if _op not in (0x1A, 0x3A, 0x5A, 0x7A, 0xDA, 0xFA, 0x80, 0x82, 0x89, 0xC2, 0xE2, 0xEB, 0x04, 0x44, 0x64, 0x0C):
        ENC.setdefault((N[_op], mode(_op)), _op)
ENC['NOP', 'imp'] = 0xEA
INV = dict(BEQ='BNE', BNE='BEQ', BCC='BCS', BCS='BCC', BMI='BPL', BPL='BMI', BVC='BVS', BVS='BVC')
ZPABS = dict(zp='abs', zpx='abx', zpy='aby')
WRITES = 'STA STX STY INC DEC ASL LSR ROL ROR'.split()


def trace(r, entries, ok):
    code, q, xr = {}, list(entries), defaultdict(set)
    while q:
        a = q.pop()
        while ok(a) and a not in code:
            n, m, l, v, _ = dis(r, a)
            assert n not in ('JAM', 'BRK'), 'no code at %x' % a
            code[a] = (n, m, l, v)
            if m == 'rel' or n == 'JSR' or (n == 'JMP' and m == 'abs'):
                xr[v].add(a)
                q.append(v)
            if n in ('RTS', 'RTI', 'JMP'):
                break
            a += l
    return code, xr


class Item:
    __slots__ = ('org', 'n', 'm', 'v', 'data', 'addr', 'raw', 'far')

    def __init__(self, org, n=None, m=None, v=None, data=None, raw=False):
        self.org, self.n, self.m, self.v, self.data, self.raw = org, n, m, v, data, raw
        self.addr, self.far = None, False

    def size(self):
        if self.data is not None:
            return len(self.data)
        if self.m == 'rel':
            return 5 if self.far else 2
        return LEN[self.m]

    def ends(self):
        return self.data is not None or self.n in ('RTS', 'JMP', 'RTI')


class Section:
    """list of items placed one after another in a list of holes"""

    def __init__(self, holes):
        self.holes, self.items, self.jumps = holes, [], []

    def place(self):
        """assign addresses; between two holes a JMP continues the code when necessary"""
        h = 0
        p, end = self.holes[0]
        self.jumps = []
        prev = None
        i = 0
        while i < len(self.items):
            it = self.items[i]
            z = it.size()
            nxt = 0 if it.ends() else 3
            if p + z + nxt > end:
                if prev is not None and not prev.ends():
                    self.jumps.append((p, it))
                    p += 3
                self.holes_used = h
                h += 1
                assert h < len(self.holes), 'section full at %x' % (it.org or 0)
                p, end = self.holes[h]
                prev = None
                continue
            it.addr = p
            p += z
            prev = it
            i += 1
        self.last = (h, p)

    def free(self):
        h, p = self.last
        return self.holes[h][1] - p + sum(b - a for a, b in self.holes[h + 1:])


class Program:
    def __init__(self, amap, imm):
        self.sections, self.amap, self.imm = {}, amap, imm
        self.where, self.stubs, self.stubmap = {}, [], {}

    def add(self, name, item):
        self.sections[name].items.append(item)
        if item.org is not None and item.org not in self.where:
            self.where[item.org] = (item, 0)
            if item.data is not None:
                for k in range(1, len(item.data)):
                    self.where[item.org + k] = (item, k)

    def target(self, v):
        """new address of an original one"""
        if v in self.where:
            it, k = self.where[v]
            return it.addr + k
        return self.amap(v)

    def layout(self):
        while True:
            for s in self.sections.values():
                s.place()
            again = False
            for s in self.sections.values():
                for it in s.items:
                    if it.m == 'rel' and not it.far and it.data is None:
                        d = self.resolve(it) - it.addr - 2
                        if not -128 <= d <= 127:
                            it.far = again = True
            if not again:
                return

    def resolve(self, it):
        return it.v if it.raw else self.target(it.v)

    def encode(self, it):
        if it.data is not None:
            return bytes(it.data)
        n, m = it.n, it.m
        if m == 'imp':
            return bytes([ENC[n, m]])
        if m == 'imm':
            v = it.v
            if isinstance(v, tuple):
                a = self.target(v[1])
                v = a & 255 if v[0] == 'lo' else a >> 8
            return bytes([ENC[n, m], v])
        a = self.resolve(it)
        assert a is not None, '%s %s %x at %x' % (n, m, it.v, it.org or 0)
        if m == 'rel':
            if it.far:
                return bytes([ENC[INV[n], 'rel'], 3, ENC['JMP', 'abs'], a & 255, a >> 8])
            return bytes([ENC[n, m], (a - it.addr - 2) & 255])
        if LEN[m] == 2:
            assert a < 256, 'zero page %x -> %x at %x' % (it.v, a, it.org or 0)
            return bytes([ENC[n, m], a])
        if a < 256 and (n, {'abs': 'zp', 'abx': 'zpx'}.get(m)) in ENC and m == 'abs':
            return bytes([ENC[n, 'abs'], a, 0])
        return bytes([ENC[n, m], a & 255, a >> 8])

    def emit(self, name, buf, base):
        s = self.sections[name]
        for it in s.items:
            d = self.encode(it)
            assert len(d) == it.size()
            buf[it.addr - base:it.addr - base + len(d)] = d
        for p, it in s.jumps:
            buf[p - base:p - base + 3] = bytes([0x4C, it.addr & 255, it.addr >> 8])
