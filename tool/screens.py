"""Data of src/screens.s: title, game over and ending. The text, music, ships and letters of the ending are in "LEVEL 09" of the disk."""
import re

ORG = 0xA400
TEXT = 0x7000
PALS = [1, 14, 2, 5, 8, 7]              # C64 colours of the palettes 0-5; 6 and 7 are for the text that fades or blinks
SHIP, LOGO = 64, 73                     # columns of the drawings
ENDING = 0x71D0                         # its music data

TITLE = {2: ('logo', 0), 3: ('logo', 1), 4: ('logo', 2), 5: ('logo', 3), 7: ('ATARI 7800', 1), 10: ('1 PLAYER ', 5), 12: ('2 PLAYERS', 3),
         14: ('PRESS FIRE TO START', 6),
         17: ('C64 GAME: MANFRED TRENZ', 0), 18: ('GRAPHIX: ANDREAS ESCHER', 0), 19: ('MUZAK: RAMIRO VACA', 0), 20: ('CHRIS HUELSBECK', 0)}
TITLE2 = {**TITLE, 10: ('1 PLAYER ', 3), 12: ('2 PLAYERS', 5)}
OVER = {11: ('GAME OVER', 0)}


def code(c):
    return ord(c) - 64 if 'A' <= c <= 'Z' else ord(c) & 63


def lines(r):
    """text of the ending: lines of up to 40 characters that end with 0 or 13"""
    out, a = [], 0x8251
    while r[a] != 0xD3:
        s = ''
        while r[a] not in (0, 13) and len(s) < 40:
            s += chr(r[a])
            a += 1
        a += 1
        out.append(s)
    return out


def logo(font):
    """'R-TYPE' with the letters of the ending, 5 x 4 times bigger and slanted: 4 zones of 31 bytes"""
    rows = []
    for y in range(32):
        bits = ''
        for c in 'R-TYPE':
            b = font[code(c)][y // 4] if c != '-' else (0x7C if y // 4 == 3 else 0)
            bits += ''.join(ch * 5 for ch in format(b, '08b'))
        k = (31 - y) // 4
        v = '0' * k + bits + '0' * (8 - k)
        if y % 4 == 3:                  # thin dark lines between the pixels of the letters
            v = '0' * len(v)
        rows.append(bytes(int(v[i:i + 8], 2) for i in range(0, 248, 8)))
    return [rows[z * 8:z * 8 + 8] for z in range(4)]


def build(r, size, ntsc):
    """(bytes that follow the code, {column: 8 lines})"""
    font = [bytes(r[0x8502 + 8 * c:][:8]) for c in range(64)]
    gfx = dict(enumerate(font))
    ship = bytes(r[0x84C2:0x84C2 + 63]) + bytes(9)
    for k in range(3):
        for x in range(3):
            gfx[SHIP + 3 * k + x] = bytes(ship[(8 * k + y) * 3 + x] for y in range(8))
    for z, l in enumerate(logo(font)):
        for x in range(31):
            gfx[LOGO + 31 * z + x] = bytes(l[y][x] for y in range(8))
    text, recs, known = bytearray(), [], {}

    def row(what, pal):
        key = what, pal
        if key not in known:
            if what == 'logo':
                rec = bytes([LOGO + 31 * pal, (0, 1, 1, 7)[pal] << 5 | 1, 0xB0, 18])
            else:
                s = what.rstrip()
                x = len(s) - len(s.lstrip())
                s = s.lstrip()
                rec = b''
                parts = [s] if len(s) < 32 else [s[:20], s[20:]]
                for t in parts:
                    if t:
                        a = TEXT + len(text)
                        text.extend(code(c) for c in t)
                        if (a & 255) + len(t) > 256:            # (MARIA adds to the low byte only, to be safe)
                            text[-len(t):-len(t)] = bytes(256 - (a & 255))
                            a = (a | 255) + 1
                        rec += bytes([a & 255, 0x60, a >> 8, pal << 5 | (32 - len(t)), x * 4])
                    x += len(t)
            known[key] = len(recs)
            recs.append(bytes([len(rec)]) + rec)
        return known[key]

    empty = row('', 0)
    middle = lambda t: ' ' * ((40 - len(t)) // 2) + t
    tabs = []
    for t in (TITLE, OVER):
        tabs.append(bytes((row(t[y][0], t[y][1]) if t[y][0] == 'logo' else row(middle(t[y][0]), t[y][1])) if y in t else empty for y in range(25)))
    end = [s.rstrip() for s in lines(r) if 'SYNDICATE' not in s]        # (the signature of those who copied the disk)
    while not end[-1]:
        end.pop()
    tabs.append(bytes([empty] * 25) + bytes(row(s, 0) for s in end) + bytes([empty] * 26))
    tabs.append(bytes((row(t[y][0], t[y][1]) if t[y][0] == 'logo' else row(middle(t[y][0]), t[y][1])) if y in t else empty for t in [TITLE2] for y in range(25)))
    last = 25 + len(end) + 1
    assert len(tabs[2]) >= last + 25 and len(tabs[2]) < 256 and len(recs) <= 64 and len(text) <= 0x700
    # tables with a fixed place, then the rest
    head = 1 + 8 + 32 + 32 + 128
    base = ORG + size + head
    pos, body = [], bytearray()
    for x in recs + tabs:
        pos.append(base + len(body))
        body += x
    ptr = pos[-4:]
    pos = (pos[:-4] + [0] * 64)[:64]
    ships = [PALS.index({6: 14, 10: 2}.get(c, c)) << 5 | 29 for c in r[0x818B:0x8193]]
    pal = bytearray(32)
    for i, c in enumerate(PALS):
        pal[4 * i + 2] = ntsc[c]
    pal[26], pal[30] = 0x08, 0x04
    out = bytes([last]) + bytes(a & 255 for a in ptr) + bytes(a >> 8 for a in ptr)
    out += bytes(r[0x8193 + 2 * i] for i in range(8)) + bytes(r[0x8194 + 2 * i] - 50 for i in range(8))
    out += bytes(r[0x81A3 + 2 * i] for i in range(8)) + bytes(ships) + bytes(pal)
    out += bytes(a & 255 for a in pos) + bytes(a >> 8 for a in pos)
    assert len(out) == head
    return out + bytes(body) + bytes(text), len(out) + len(body), gfx
