"""How the background of levels 2, 6 and 7 moves on the screen, picture by picture.
  python3 test/parallax.py R-Type_C64_EN.zip level cells          addresses for CELLS of test/parallax.lua
  python3 test/parallax.py R-Type_C64_EN.zip level log.txt        reads its output"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tool'))
import charanim, gfx, unpack
files = unpack.load(sys.argv[1])
base, n = unpack.main_image(files), int(sys.argv[2])
bg = gfx.background(unpack.level_image(files, n, base)[0], base, n)
groups = range(0x80, 0x90, 4) if n == 6 else range(0xB4, 0xC0, 4)
if sys.argv[3] == 'cells':
    print(' '.join('%x' % charanim.where(bg['at'], g + i, y)[-1] for g in groups for y in range(8) for i in range(4)))
    sys.exit()
rows = [int.from_bytes(bytes(bg['ch'][g + i][y] for i in range(4)), 'big') for g in groups for y in range(8)]
P = []
for l in open(sys.argv[3]):
    if l.startswith('PAR'):
        _, f, step, ground, line, d = l.split()
        d = bytes.fromhex(d)
        now = [int.from_bytes(d[i:i + 4], 'big') for i in range(0, len(d), 4)]
        turn = [[k for k in range(16) if all((a >> 2 * k | a << 32 - 2 * k) & 0xFFFFFFFF == b for a, b in zip(rows[g:g + 8], now[g:g + 8]))]
                for g in range(0, len(rows), 8)]
        P.append((int(f), int(step), int(ground), int(line), [t[0] if t else None for t in turn]))
apart = sum(len(set(p[4])) > 1 for p in P)
moves, ground, line = collections.Counter(), 0, []
for a, b in zip(P, P[1:]):
    g = (b[2] - a[2] + 128) % 256 - 128
    d = (a[4][0] - b[4][0] + g + 8) % 16 - 8 if None not in (a[4][0], b[4][0]) else None     # to the left
    moves[d] += 1
    ground += g
    line += [b[3] if b[3] < 200 else b[3] - 263] if b[3] >= 0 and None not in a[4] else []
left = sum(k * v for k, v in moves.items() if k)
back = sum(v for k, v in moves.items() if k and k < 0)
print('level %d: %d pictures, ground %d px, background %d px (C64: %.0f); moves %s; backwards %d; rows apart in %d; finished between lines %s (the scenery starts at 49)' % (
    n, len(P), ground, left, ground * (5 / 3 if n == 6 else 1 / 3), dict(sorted(moves.items(), key=str)), back, apart, (min(line, default=0), max(line, default=0))))
if os.getenv('SHOW'):
    for a, b in zip(P, P[1:]):
        if None not in (a[4][0], b[4][0]) and (a[4][0] - b[4][0] + (b[2] - a[2] + 128) % 256 - 128 + 8) % 16 - 8 not in (0, 1, 2):
            print(a, b)
sys.exit(back + apart > 0 or max(line, default=0) > 48)
