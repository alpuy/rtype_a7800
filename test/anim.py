"""Checks the characters that move (tool/charanim.py) in a memory dump.
  python3 test/anim.py R-Type_C64_EN.zip dump.ram level"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tool'))
import charanim, gfx, unpack
files = unpack.load(sys.argv[1])
base = unpack.main_image(files)
n = int(sys.argv[3])
r = unpack.level_image(files, n, base)[0]
d = open(sys.argv[2], 'rb').read()
bg = gfx.background(r, base, n)
at, ch, bad = bg['at'], bg['ch'], []
now = {}
for c, l in at.items():
    v = {bytes(d[q] for q in (charanim.where(at, c, y)[i] for y in range(8))) for i in range(len(l))}
    if len(v) > 1:
        bad.append('copies of %02x differ' % c)
    if v:
        now[c] = v.pop()
text = ''
if n in (2, 6, 7):
    for g in (range(0x80, 0x90, 4) if n == 6 else range(0xB4, 0xC0, 4)):
        def rows(f):
            return [int.from_bytes(bytes(f[g + i][y] for i in range(4)), 'big') for y in range(8)]
        a, b = rows(ch), rows(now)
        t = [k for k in range(16) if all((v >> 2 * k | v << 32 - 2 * k) & 0xFFFFFFFF == w for v, w in zip(a, b))]
        text += ' group %02x turned %s' % (g, t)
        if not t:
            bad.append('group %02x is not a turn of the original' % g)
if n in (1, 4):
    first = min(at)
    pix = sum(v >> q & 3 > 0 for x in now.values() for v in x for q in (0, 2, 4, 6))
    pat = {first + i: bytes(charanim.CONV[v] for v in base[0x9f83 + 8 * i:0x9f8b + 8 * i]) for i in range(17)}
    text = ' %d pixels' % pix
    if pix > 6 and (n == 4 or any(v & ~w & 255 for c in now for v, w in zip(now[c], pat[c]) if pix > 60)):
        bad.append('neither stars nor pattern')
print('level %d:%s %s' % (n, text, '; '.join(bad) or 'ok'))
sys.exit(bool(bad))
