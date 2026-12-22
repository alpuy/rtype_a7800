"""R-Type (C64, "Beastie Boys" 3 disk version): disk images -> memory images.

No C64 code is executed: the three packers used on the disk are reimplemented here.
  main_image(files)     64 KB image with the game, as it is when the crack jumps to $6500
  level_image(files,n)  the same image with "LEVEL 0n" loaded on top; also the loaded ranges
"""
import io
import zipfile


def d64_files(d):
    def off(t, s):
        spt = lambda t: 21 if t < 18 else 19 if t < 25 else 18 if t < 31 else 17
        return (sum(spt(i) for i in range(1, t)) + s) * 256
    out, t, s, seen = {}, 18, 1, set()
    while t and (t, s) not in seen:
        seen.add((t, s))
        b = d[off(t, s):off(t, s) + 256]
        for i in range(0, 256, 32):
            e = b[i:i + 32]
            if e[2] & 7 != 2:
                continue
            f, ft, fs, sf = b'', e[3], e[4], set()
            while ft and (ft, fs) not in sf:
                sf.add((ft, fs))
                x = d[off(ft, fs):off(ft, fs) + 256]
                f += x[2:] if x[0] else x[2:x[1] + 1]
                ft, fs = x[0], x[1]
            out[e[5:21].rstrip(b'\xa0').decode('latin1')] = f
        t, s = b[0], b[1]
    return out


def load(path):
    """files of the disk that holds the game (.zip or .d64)"""
    data = open(path, 'rb').read()
    disks = [data]
    if data[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(data))
        disks = [z.read(n) for n in sorted(z.namelist()) if n.lower().endswith('.d64')]
    for d in disks:
        if len(d) >= 174848:
            f = d64_files(d)
            if 'R-TYPE+' in f and 'LEVEL 01' in f:
                return f
    raise SystemExit('No disk with "R-TYPE+" and "LEVEL 01" found in ' + path)


class _Bits:
    def __init__(self, src, pos=0):
        self.src, self.p, self.cur, self.n = src, pos, 0, 0

    def byte(self):
        if self.p >= len(self.src):
            raise EOFError
        self.p += 1
        return self.src[self.p - 1]

    def get(self, n):
        v = 0
        for _ in range(n):
            if not self.n:
                self.cur, self.n = self.byte(), 8
            self.n -= 1
            v = v << 1 | (self.cur >> self.n & 1)
        return v


def _layer1(prg):
    """LZ packer. The tail of its own code and its tables are the start of the stream."""
    src = prg[2 + 0x900 - 0x801:]
    tab = src[0x45:0x89]                        # lives at $0379 when it runs
    t79, t7d, t90, ta4 = tab, tab[4:], tab[0x17:], tab[0x2b:]
    b = _Bits(src, 0x89)
    b.n = 1                                     # one pending bit, 0
    out = bytearray()
    try:
        while True:
            if not b.get(1):
                n = 1
                if not b.get(1):
                    for x in (3, 2, 1, 0):
                        n = b.get(t79[x])
                        if n:
                            n += t7d[x]
                            break
                    else:
                        n = b.get(10)
                for _ in range(n):
                    c = b.byte()
                    if b.p == len(src):
                        raise EOFError
                    out.append(c)
            if b.get(1):
                length, k = 2, 0
            elif not b.get(1):
                length, k = 3, 1
            else:
                v = b.get(2)
                if v < 2:
                    length, k = 4 + v, 2
                elif v == 2:
                    length, k = 6 + b.get(2), 3
                else:
                    length, k = b.get(8), 4
            i = (k + 1) * 4 + b.get(2)
            o = b.get(t7d[i]) + t90[i + 1] + 256 * ta4[i + 1] + 1
            for _ in range(length):
                out.append(out[-o])
    except EOFError:
        return bytes(out)


def _layer2(img):
    """RLE packer, unpacked backwards: marker $A3 $00 count value."""
    size = img[0x839] | img[0x83a] << 8
    src = img[0x92a:0x92a + size]
    m, d, s, literal = bytearray(65536 + 8), 0xFD00, size, True
    while d > 0x801:
        s, d = s - 1, d - 1
        m[d] = src[s]
        if literal or m[d] != 0xA3 or m[d + 1]:
            literal = False
            continue
        n, v = m[d + 2], m[d + 3]
        assert n >= 4
        d += 4 - n
        m[d:d + n] = bytes([v]) * n
        literal = True
    assert s == 0
    return m


def main_image(files):
    l1 = _layer1(files['R-TYPE+'])
    # after the intro: $24AD.. is moved to $0801.. ; after the RLE layer: $4000.. to $0801..
    l2 = bytes(0x801) + l1[0x24ad - 0x801:]
    l3 = _layer2(l2)
    img = bytes(0x801) + bytes(l3[0x4000:0xFD00])
    img = bytearray(img.ljust(65536 + 4, b'\0'))
    assert img[0x812:0x815] == b'\x4c\x00\x80', 'unknown edition of the disk'
    return img


def unpack_level(f):
    """[(start, data)] of a LEVEL file (loader at $6000)"""
    b = _Bits(f)
    chunks, first, mem = [], b.byte(), bytearray(65536)     # copies may reach back into earlier chunks

    class Done(Exception):
        pass

    while first is not None:
        b.n = b.byte()
        b.cur = first >> (8 - b.n) if b.n else 0       # the pending bits are the top ones
        start = b.byte() | b.byte() << 8
        end = b.byte() | b.byte() << 8
        d, nxt = start, None

        def get(n):
            nonlocal nxt
            v = 0
            for _ in range(n):
                if not b.n:                     # the end is only tested when a new byte is needed
                    if d == end:
                        nxt = b.byte() if b.p < len(f) else None
                        raise Done
                    b.cur, b.n = b.byte(), 8
                b.n -= 1
                v = v << 1 | (b.cur >> b.n & 1)
            return v

        def far():
            if not get(1):
                return get(16)
            return get(8) if get(1) else get(12)
        try:
            while True:
                n = get(3)
                if n == 7:
                    n = get(10) if get(1) else get(4) + 7
                for _ in range(n):
                    mem[d] = b.byte()
                    d += 1
                v = get(2)
                if v == 0:
                    length, o = 2, get(8)
                elif v == 2:
                    length, o = 3, get(8) if get(1) else get(14)
                elif v == 1:
                    length, o = 4, far()
                else:
                    if not get(1):
                        length = 5 + get(1)
                    elif not get(1):
                        length = 7 + get(2)
                    else:
                        length = get(8)
                    o = far()
                for _ in range(length):
                    mem[d] = mem[d - o]
                    d += 1
                assert d <= end
        except Done:
            pass
        chunks.append((start, bytes(mem[start:end])))
        first = nxt
    return chunks


def level_image(files, n, base=None):
    img = bytearray(base or main_image(files))
    ch = unpack_level(files['LEVEL %02d' % n])
    for a, d in ch:
        img[a:a + len(d)] = d
    return img, [(a, a + len(d)) for a, d in ch]
