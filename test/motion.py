"""motion.py motion.txt...: do sprites tremble? (test/motion.lua)
back = the sprite goes one pixel back and forth in less than 12 pictures, though its X does not;
loose = a sprite that moves with the ground changes its distance to it"""
import collections, sys


def back(v):
    ch = [(i, b - a) for i, (a, b) in enumerate(zip(v, v[1:])) if a != b and abs(b - a) < 4]
    return sum(1 for (i, p), (j, q) in zip(ch, ch[1:]) if p * q < 0 and j - i < 12)


for name in sys.argv[1:]:
    tr = collections.defaultdict(list)
    for k, ln in enumerate(open(name)):
        w = ln.split()
        for e in w[2:]:
            i, p = e.split(':')
            x, y, c = map(int, p.split(','))
            tr[int(i)].append((k, x, int(w[1]), c))
    T = collections.Counter()
    for t in tr.values():
        seg = [[t[0]]]
        for a, b in zip(t, t[1:]):
            if b[0] - a[0] > 1 or abs(b[1] - a[1]) > 12:
                seg.append([])
            seg[-1].append(b)
        for s in seg:
            plain = [x >> 1 for _, x, _, _ in s]
            now = [x + ((x ^ f) & 1 if c else 0) >> 1 for _, x, f, c in s]
            T['pictures'] += len(s)
            T['back X'] += back([x for _, x, _, _ in s])
            T['back before'] += back(plain)
            T['back now'] += back(now)
            for h, k in ((plain, 'loose before'), (now, 'loose now')):
                for i in range(1, len(s)):
                    if s[i][3] and s[i - 1][3] and (s[i][1] - s[i][2] - s[i - 1][1] + s[i - 1][2]) & 7 == 0:
                        T[k] += (h[i] - (s[i][2] >> 1) - h[i - 1] + (s[i - 1][2] >> 1)) & 3 != 0
    print(name.split('/')[-2], dict(T))
