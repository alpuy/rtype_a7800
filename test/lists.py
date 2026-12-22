"""Compares the background lists that the engine keeps in RAM with the map and the characters of the level.
  python3 test/lists.py R-Type_C64_EN.zip dump.ram level
dump.ram: written by test/play.sh with DUMP=frame"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'tool'))
import gfx, levels, unpack
files = unpack.load(sys.argv[1])
base = unpack.main_image(files)
n = int(sys.argv[3])
r = unpack.level_image(files, n, base)[0]
raw, m, ch, _, anim = gfx.tiles(r, base, n)
d = open(sys.argv[2], 'rb').read()
S = json.load(open(os.path.join(H, '..', 'tool', 'engine.json')))['symbols']
wrong = changed = seen = 0
near = d[S['rcol']] + 256 * d[S['rcol'] + 1] - 41         # (the game's own counter goes on when the map has stopped)
cam = near + (d[S['cam']] - near + 128) % 256 - 128
if n == 3:                              # the ship: where the script of the level says, and the characters of its screen
    import gamecode
    L = gamecode.LEVELVARS
    b = d[S['shown']]
    left, top = d[L + 16 + b], d[L + 18 + b]
    a, w, h = levels.SHIP
    at = lambda x, y: r[a + y * w + x] if 0 <= x < w and 0 <= y < h else 0
    pos = 256 - d[S['bpos'] + b] & 255              # fine position
    for y in range(19):
        z, line = 0x6800 + b * 0xC00 + y * 160, {}
        for i in range(0, d[S['zend'] + b * 19 + y], 4):
            lo, pw, hi, x = d[z + i:z + i + 4]
            for k in range(32 - (pw & 31)):
                line[(x - (256 if x >= 164 else 0)) + 4 * k] = bytes(d[(hi + 7 - j) * 256 + lo + k] for j in range(8))
        for col in range(39):
            c = at(left + col - 40, top + y - 9)
            seen += 1
            if line.get(col * 4 + pos, bytes(8)) != ch[c]:
                wrong += 1
                if wrong < 6 and '-v' in sys.argv:
                    print('  row', y, 'column', col, 'char %02x' % c)
            if (left, top) == (d[L + 14], d[L + 15]) and ch[d[0x6000 + 40 * y + col]] != ch[c]:
                changed += 1            # (shots on the screen, which the game puts back later)
    cam = left
for b in (d[S['shown']],) if n != 3 else ():           # the buffer on the screen: the other one may be half drawn
    pos = d[S['bpos'] + b]
    # column of the left border: nearest to the camera with the same low bits
    c0 = min(range(cam * 4 - 100, cam * 4 + 104), key=lambda v: (((v & 255) != pos), abs(v - cam * 4)))
    pend = d[S['bpend'] + b]
    for y in range(19):
        a = 0x6800 + b * 0xC00 + y * 160
        line = {}
        for i in range(0, d[S['zend'] + b * 19 + y], 4):
            lo, pw, hi, x = d[a + i:a + i + 4]
            w = 32 - (pw & 31)
            x -= 256 if x >= 164 else 0
            for k in range(w):
                line[x + 4 * k] = b'' if hi == 0x80 else bytes(d[(hi + 7 - j) * 256 + lo + k] for j in range(8))
        for col in range((c0 + 3) // 4, (c0 + 160 - (4 if pend else 0)) // 4):
            x = col * 4 - c0
            got = line.get(x, bytes(8))
            cell = m[y * 512 + col] if col >= 0 else 0
            seen += 1
            if cell in anim:
                got = ch[cell]          # these change: they are checked against the C64 rules in test/anim.py
            if got != ch[cell]:
                # cells that the game itself has changed on its screen
                now = d[0x6000 + y * 40 + col - cam] if 0 <= col - cam < 39 else raw[y * 512 + col] if col >= 0 else 0
                if col >= 0 and now != raw[y * 512 + col]:
                    changed += 1
                else:
                    wrong += 1
                    if wrong < 6 and '-v' in sys.argv:
                        print('  buffer', b, 'row', y, 'column', col, 'x', x, 'char %02x' % cell, 'has', got.hex(), 'must be', ch[cell].hex())
print('level %d column %d: %d cells, %d wrong, %d changed by the game' % (n, cam, seen, wrong, changed))
sys.exit(wrong > 0)
