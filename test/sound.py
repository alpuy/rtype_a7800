"""sound.py R-Type_C64_EN.zip pokey.log level : are the notes the ones of the tune? (log written by pokey.lua)
Channels 1-3 have to be the same in every tick; channel 4 too, but for the effects."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tool'))
import pokey
import unpack

files = unpack.load(sys.argv[1])
base = unpack.main_image(files)
image = bytearray(unpack.level_image(files, min(int(sys.argv[3]), 8), base)[0])
if sys.argv[3] == '9':                  # the ending
    a = 0x71D0
    image[a:0x8000] = unpack.level_image(files, 9, base)[0][a:0x8000]
    v, back = pokey.tune(bytes(image), 0, a)
else:
    v, back = pokey.tune(bytes(image), 3)
runs = open(sys.argv[2]).read().split('tune\n')
run = [ln.split() for ln in max(runs, key=lambda r: len({ln.split()[1] for ln in r.splitlines()})).splitlines()]


def ctl(c):
    return (0x80 if c & 0x10 else 0xA0) | c & 15


bad = fx = 0
last = [0, 0, 0]
for i, ln in enumerate(run):
    b = bytes.fromhex(ln[1])
    k = i if i < len(v[0]) else back + (i - back) % (len(v[0]) - back)
    for x in range(3):
        c, n = v[x][k]
        if n is not None:
            last[x] = n
        got = ((b[0] | b[2] << 8, b[3]), (b[4], b[5]), (b[6], b[7]))[x]
        ok = got[1] == ctl(c) and (not c & 15 or got[0] == last[x]) or not c & 15 and not got[1] & 15
        if x < 2:
            bad += not ok
        else:
            fx += not ok
print('level %s: %d ticks (tune of %d), wrong %d, channel 4 taken by effects %d ticks, last write at line %s' % (
    sys.argv[3], len(run), len(v[0]), bad, fx, max(int(x[2]) for x in run)))
sys.exit(bad > 0)
