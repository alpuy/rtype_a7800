"""Data of level 3 for src/level3.s: the runs of the giant ship, its movements and its characters."""
from collections import Counter

from levels import COLS, ROWS, SHIP

ORG = 0xB580
WIDTH = 40                              # column of the ship on its board


def data(r, bg, at):
    """at = address after the code"""
    a, w, h = SHIP
    size = max(s + k for line in bg['runs'] for _, k, _, s in line)
    votes = [Counter() for _ in range(size)]
    rows = []
    for y in range(h):
        x0 = 40 + 100 * (y // ROWS)
        out = []
        for x, k, q, s in bg['runs'][y % ROWS]:
            if x0 <= x < x0 + 90:
                assert q == 0 and k < 32
                out.append(bytes([x - x0 + WIDTH, k | s >> 8 << 5, s & 255]))
                for i in range(k):
                    c = bg['map'][y % ROWS * COLS + x + i]
                    votes[s + i][c] += 1
        rows.append(bytes([len(out)]) + b''.join(out))
    # equal drawings share their place: do they do the same when something hits them?
    solid = lambda c: r[0x8D6C + c]
    mixed = sum(len({solid(c) for c in v}) > 1 for v in votes)
    chars = bytes(v.most_common(1)[0][0] if v else 0 for v in votes)
    p = at + 2 * h + len(chars)
    lo, hi = bytearray(), bytearray()
    for x in rows:
        lo.append(p & 255)
        hi.append(p >> 8)
        p += len(x)
    return bytes(lo + hi) + chars + b''.join(rows), mixed
