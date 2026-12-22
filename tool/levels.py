"""Levels: map builder (same data as the routine at $162F), characters and colour runs for MARIA."""
ROWS, COLS, WIN = 19, 512, 41
BLANK = 7                       # palette number used in the run table for "draw nothing"
MAXRUN = 14                     # drawn runs allowed in any 41 column window (DMA budget)


def word(r, a):
    return r[a] | r[a + 1] << 8


SHIP = 0x8E6C, 79, 23           # level 3: the giant ship, its width and height


def build_map(r, n):
    m = bytearray(ROWS * COLS)
    if n == 3:                          # rows 0-18 of the ship in column 40, the others in column 140 (only to make the strips)
        a, w, h = SHIP
        for y in range(h):
            i = y % ROWS * COLS + 40 + 100 * (y // ROWS)
            m[i:i + w] = r[a + y * w:a + y * w + w]
        return m
    p = word(r, 0x13aa + n * 2 - 2)
    while r[p] != 0xFF:
        b = r[p] & 127
        s = r[0x8e6c + b] | r[0x8ecf + b] << 8
        nx, ny, step = (r[p + 3], r[p + 4], 5) if r[p] & 128 else (1, 1, 3)
        w, h = r[s], r[s + 1]
        col, y = r[p + 1] + (r[p + 2] >> 7) * 256, r[p + 2] & 127
        for j in range(ny * h):
            if y + j >= ROWS:
                break
            for i in range(nx * w):
                c = r[s + 2 + (j % h) * w + i % w]
                if c and col + i < COLS:
                    m[(y + j) * COLS + col + i] = c
        p += step
    return m


def convert_char(d, colour):
    """C64 multicolour chars already have the MARIA 160A format; hires ones lose half their columns"""
    if colour & 8:
        return bytes(d)
    return bytes(sum(3 << q for q in (0, 2, 4, 6) if b >> q & 3) for b in d)


def uses3(d):
    return any(b >> q & 3 == 3 for b in d for q in (0, 2, 4, 6))


def level_chars(base, r, n=0):
    """256 chars: 192 of the level + 64 common ones; and the third colour of each (None = not used)"""
    ch, col = [], []
    for c in range(256):
        d = r[0x86ac + c * 8:][:8] if c < 192 else base[0x8c53 + (c - 192) * 8:][:8]
        k = r[0x8cac + c] & 15 if n != 3 else 9
        ch.append(convert_char(d, k))
        col.append(k & 7 if uses3(ch[-1]) else None)
    return ch, col


def make_runs(row, blank, mask, npal, longest=31):
    """greedy runs [length, palette]; a char without colour 3 looks the same in every palette"""
    out, x, end = [], 0, len(row)
    while x < end:
        e = x
        while e < end and e - x < longest and blank[row[e]]:
            e += 1
        if e - x >= 4 or e == end:
            out.append([e - x, BLANK])
            x = e
            continue
        s, m = x, (1 << npal) - 1
        while x < end and x - s < longest and m & mask[row[x]]:
            if x > s and x + 4 <= end and all(blank[c] for c in row[x:x + 4]):
                break
            m &= mask[row[x]]
            x += 1
        out.append([x - s, (m & -m).bit_length() - 1])
    return out


def limit_runs(row, runs, mask, maxrun=MAXRUN, longest=31):
    """merge neighbours (cheapest first) until every window fits the DMA budget"""
    def cost(a, b, q):
        return sum(not mask[c] >> q & 1 for c in row[a:b])
    while True:
        st, p = [], 0
        for w, _ in runs:
            st.append(p)
            p += w
        bad = set()
        for x0 in range(len(row) - WIN + 1):
            i = [i for i, (w, q) in enumerate(runs) if q != BLANK and st[i] < x0 + WIN and st[i] + w > x0]
            if len(i) > maxrun:
                bad.update(i)
        best = None
        for i in bad:
            j = i + 1
            if j not in bad or runs[i][0] + runs[j][0] > longest:
                continue
            a, mid, b = st[i], st[j], st[j] + runs[j][0]
            old = cost(a, mid, runs[i][1]) + cost(mid, b, runs[j][1])
            for q in {runs[i][1], runs[j][1]}:
                k = (cost(a, b, q) - old, b - a, i, q)
                if best is None or k < best:
                    best = k
        if best is None:
            break
        _, w, i, q = best
        runs[i:i + 2] = [[w, q]]
    p = lost = 0
    for w, q in runs:
        if q != BLANK:
            lost += cost(p, p + w, q)
        p += w
    return runs, lost


def dma(runs):
    """worst DMA cost (cycles) of a row at any scroll position"""
    st, p, worst = [], 0, 0
    for w, _ in runs:
        st.append(p)
        p += w
    for x0 in range(p - WIN + 1):
        worst = max(worst, sum(10 + 6 * (min(s + w, x0 + WIN) - max(s, x0))
                               for s, (w, q) in zip(st, runs) if q != BLANK and s < x0 + WIN and s + w > x0))
    return worst


def convert_level(base, r, n):
    m = build_map(r, n)
    ch, col = level_chars(base, r)
    pals = sorted({col[c] for c in set(m) if col[c] is not None})
    assert len(pals) <= 6, 'too many palettes'
    allp = (1 << len(pals)) - 1
    mask = [1 << pals.index(k) if k in pals else allp for k in col]
    blank = [not any(d) for d in ch]
    rows, lost = [], 0
    for y in range(ROWS):
        row = m[y * COLS:(y + 1) * COLS]
        a, b = limit_runs(row, make_runs(row, blank, mask, len(pals)), mask)
        rows.append(a)
        lost += b
    last = max(i % COLS for i, c in enumerate(m) if c)
    return dict(n=n, map=m, chars=ch, pals=pals, rows=rows, lost=lost, cells=sum(map(bool, m)),
                common=(r[0x13ca + n - 1] & 15, r[0x13d2 + n - 1] & 15), last=last,
                dma=max(map(dma, rows)))
