"""Reads the music and effects of the game (its own pattern format, not SID code) from a level image.

Player(image) follows the format step by step and gives, per 1/50 s, the values the C64's sound chip would get.
Addresses are those of the player's variables in the original, so that they can be compared with its listing.
"""
DATA = 0x6D40


class Player:
    def __init__(self, image, data=DATA):
        self.m = m = bytearray(image[:0x10000].ljust(0x10000, b'\0'))
        self.sid = bytearray(25)
        for i in range(22):                                 # table of tables, relative to its own address
            v = (m[data + 2 * i] | m[data + 2 * i + 1] << 8) + data
            m[0x6388 + 2 * i], m[0x6389 + 2 * i] = v & 255, v >> 8 & 255
        m[0x63B4] = 0x2C
        m[0x6386] = 0
        m[0x63BF] = m[0x63C1] = 0xFF

    def w(self, a):
        return self.m[a] | self.m[a + 1] << 8

    def tune(self, n):
        m = self.m
        t = self.w(0x63A0) + n
        self.sid[:] = bytes(25)
        m[0x6380] = m[t]
        m[0x6383], m[0x6382] = m[t + 0x40], m[t + 0x20]     # last position, position to go back to
        m[0x63FA], m[0x6384] = m[t + 0x80], m[t + 0xA0]     # ticks per row, rows per position
        for i in range(4):
            m[0x6424 + i] = m[t + 0x60] >> i & 1
        for x in (2, 1, 0):
            m[0x63F3 + x] = m[0x642B + x] = 0xE6
            self.position(x)
            m[0x640F + x] = m[0x63F0 + x] = m[0x63C9 + x] = 0
        m[0x63BF] = 0xFF
        m[0x63B5] = m[0x6385] = m[0x63FB] = m[0x63FC] = 0
        m[0x63F9] = m[0x6386] = 1
        m[0x6380] = m[0x6380] + 1 & 255

    def effect(self, n, x=2):
        m = self.m
        pos, m[0x6380] = m[0x6380], n
        self.position(x)
        m[0x63C9 + x] = m[0x6384]
        m[0x6380] = pos

    def position(self, x):
        """voice x starts the pattern of the current position"""
        m = self.m
        y = m[0x6380]
        m[0x63DB + x] = 1
        for a, t in ((0x63DE, 0x638E), (0x63E1, 0x6394), (0x63E4, 0x639A), (0x63D8, 0x6388)):
            m[a + x] = m[self.w(t + 2 * x) + y & 0xFFFF]
        p = m[0x63D8 + x] & 0x7F
        m[0x63CC + x] = m[self.w(0x63B2) + p]
        m[0x63CF + x] = 1
        q = self.w(0x63A2) + 2 * p
        m[0x63D2 + x], m[0x63D5 + x] = m[q], m[q + 1]

    def tick(self):
        m = self.m
        if not m[0x6386]:
            return
        if m[0x63B5]:
            for x in (2, 1, 0):
                self.row(x)
            m[0x6385] = m[0x6385] + 1 & 255
            m[0x63B5] = 0
            return
        m[0x63F9] = m[0x63F9] - 1 & 255
        if m[0x63F9] == 0:
            m[0x63F9], m[0x63B5] = m[0x63FA], 2
            for x in (2, 1, 0):
                self.voice(x)
        else:
            for x in (2, 1, 0):
                self.voice(x)
            if m[0x63F9] == 1:
                return self.advance()
        self.sid[0x17] = m[0x63FB]
        self.sid[0x18] = m[0x63FC] & 0xF0 | m[0x637F]
        self.sid[0x16] = m[0x646D]

    def advance(self):
        m = self.m
        if not m[0x63BC] and m[0x6385] < m[0x6384]:
            return
        m[0x6385] = m[0x63BC] = 0
        if m[0x6380] == m[0x6383]:
            m[0x6380] = m[0x6382]
        for x in (2, 1, 0):
            if not m[0x63C9 + x]:
                self.position(x)
        m[0x6380] = m[0x6380] + 1 & 255

    def quiet(self, x):
        m = self.m
        self.sid[7 * x + 4] = 8
        m[0x640F + x], m[0x63F3 + x] = 8, 0xE6
        m[0x6428 + x] = m[0x63CF + x] = 0
        self.voice(x)

    def row(self, x):
        m = self.m
        if m[0x63C9 + x]:
            m[0x63C9 + x] -= 1
            if not m[0x63C9 + x]:
                m[0x63D8 + x] = 0xFE
                return self.quiet(x)
        m[0x63CF + x] = m[0x63CF + x] - 1 & 255
        if m[0x63CF + x]:
            return self.voice(x)
        m[0x63CF + x] = 1
        d = m[0x63D8 + x]
        if d == 0xFE:
            return self.voice(x)
        if d == 0xFF:
            return self.quiet(x)
        p = m[0x63D2 + x] | m[0x63D5 + x] << 8
        y = 2
        if m[0x63CC + x]:
            m[0x63CF + x] = m[p + 2]
            y = 3
        q = p + y & 0xFFFF
        m[0x63D2 + x], m[0x63D5 + x] = q & 255, q >> 8
        if m[q] == 0xFF:                                    # end of the pattern: next position for all the voices
            m[0x63BC] = 0xFF
        n = m[p]
        if not n:
            return self.voice(x)
        c = x                                               # voice the note sounds on
        if d & 0x80:                                        # patterns that alternate between two voices
            m[0x63DB + x] = m[0x63DB + x] + 1 & 1
            if not m[q]:
                c = (x + m[0x63DB + x]) % 3
        if n == 0x80:
            m[0x642F] = m[0x63F0 + c] = 0
            return self.voice(x)
        note = (n & 0x7F) + m[0x63DE + x] & 255
        b = m[p + 1]
        prog, ins = (b >> 4) + m[0x63E4 + x] & 255, (b & 15) + m[0x63E1 + x] & 255
        m[0x642F] = n
        if n & 0x80:
            self.instrument(c, ins)
        m[0x642B + c], m[0x6409 + c], m[0x63ED + c] = ins, prog, note
        for a in (0x643B, 0x643E, 0x6447, 0x644A, 0x63FD, 0x6400, 0x6441, 0x6444):
            m[a + c] = 0
        m[0x63F0 + c] = n

    def pulse(self, x, v):
        m = self.m
        m[0x641B + x] = v >> 4
        m[0x6455 + x] = (v >> 4 ^ 15) + 1
        m[0x6418 + x] = v << 4 & 255

    def instrument(self, x, n):
        m = self.m
        i = self.w(self.w(0x63A4) + 2 * n)
        r = m[i:i + 16]
        m[0x6412 + x], m[0x6415 + x] = r[0], r[1]
        m[0x6432 + x] = m[0x6435 + x] = (r[2] >> 4) + 1
        if r[2] & 1 or n != m[0x642B + x]:
            self.pulse(x, r[3])
            m[0x641E + x], m[0x6421 + x] = r[4], r[5]
        m[0x645E + x] = m[0x6467 + x] = r[6]
        m[0x645B + x] = m[0x646A + x] = r[6] >> 1
        m[0x6458 + x], m[0x6461 + x], m[0x6464 + x], m[0x6438 + x] = r[7], r[8], r[9], r[10]
        if r[11] != 0xFF:
            m[0x63FC], m[0x63FB], m[0x646D], m[0x6470], m[0x6473] = r[11], r[12], r[13], r[14], r[15]
        m[0x63F3 + x] = 1

    def voice(self, x):
        m = self.m
        if m[0x63D8 + x] == 0xFF:
            return
        self.program(x)
        self.sweep(x)
        self.vibrato(x)
        if x == 0:
            v = (m[0x63FC] & 15) * 2
            if m[0x6470]:
                m[0x646D] = m[0x646D] + v & 255
                m[0x6470] -= 1
            elif m[0x6473]:
                m[0x646D] = m[0x646D] - v & 255
                m[0x6473] -= 1
        y = m[0x640C + x]
        a = m[0x6CD2 + y] + m[0x6438 + x]
        a = (a & 255) + m[0x63FD + x]                       # the carry of the first addition is lost, as in the original
        m[0x63E7 + x] = a & 255
        m[0x63EA + x] = m[0x6C72 + y] + m[0x6400 + x] + (a >> 8) & 255
        self.slide(x)
        # output
        s, o = self.sid, 7 * x
        s[o + 4] = (m[0x63F0 + x] >> 7 if m[0x6428 + x] else 0) | m[0x640F + x]
        s[o + 5], s[o + 6], s[o + 2], s[o + 3] = m[0x6412 + x], m[0x6415 + x], m[0x6418 + x], m[0x641B + x]
        f = m[0x63E7 + x] | m[0x63EA + x] << 8
        g = m[0x6447 + x] | m[0x644A + x] << 8
        if m[0x644D + x]:
            f = g + (m[0x63FD + x] | m[0x6400 + x] << 8) if m[0x6450 + x] else f + g
        s[o], s[o + 1] = f & 255, f >> 8 & 255

    def begin(self, x):
        m = self.m
        m[0x63F3 + x] = m[0x63F6 + x] = m[0x63B6 + x] = 0
        q = self.w(0x63A6) + (m[0x6409 + x] * 2 & 255)
        m[0x6403 + x], m[0x6406 + x] = m[q], m[q + 1]

    def program(self, x):
        """the little program of the note: arpeggio, waveforms, slides, pulse width"""
        m = self.m
        if m[0x63F3 + x] == 0xE6:
            return
        if m[0x63F3 + x]:
            self.begin(x)
        for _ in range(300):
            p = m[0x6403 + x] | m[0x6406 + x] << 8
            y = m[0x63F6 + x]
            if m[0x63B6 + x]:
                m[0x63B6 + x] -= 1
                return
            c, r = m[p + y], m[p + y + 1:p + y + 4]
            y += 1
            if c < 0xE0:
                m[0x640C + x] = (c if c & 0x80 else c + m[0x63ED + x]) & 0x7F
                m[0x644D + x] = 0
                m[0x63F6 + x] = y & 255
                return
            if c == 0xE0:
                m[0x644D + x] = 1
                m[0x63F6 + x] = y & 255
                return
            if c == 0xF4:
                m[0x63B6 + x] = r[0]
                y += 1
            elif c == 0xE5:
                self.portamento(x, r)
                y += 3
            elif c == 0xE3:
                self.pulse(x, r[0])
                m[0x641E + x], m[0x6421 + x] = r[1], r[2]
                y += 3
            elif c == 0xE4:
                m[0x646D], m[0x6470], m[0x6473] = r
                y += 3
            elif c == 0xE7:
                y = r[0]
            elif c == 0xE6:
                m[0x63F3 + x] = c
                return
            elif c == 0xE8:
                m[0x6409 + x] = r[0]
                self.begin(x)
                continue
            else:
                if c in (0xE1, 0xE2):
                    m[0x6428 + x] = c == 0xE1
                    c = r[0]
                    y += 1
                m[0x640F + x] = c if c < 0xE1 else m[0x6D31 + c - 0xE9]
            m[0x63F6 + x] = y & 255
        raise ValueError('endless note program')

    def portamento(self, x, r):
        m = self.m
        m[0x6450 + x] = 0
        inv, a = 0, r[0]
        if a == 0x30 or a >= 0x20:
            if a != 0x30:
                m[0x6450 + x] = a
            m[0x6447 + x], m[0x644A + x] = m[0x63E7 + x], m[0x63EA + x]
            a &= 0x10
        if a == 0x10:
            inv = 0xFF
        m[0x6441 + x] = m[0x6444 + x] = (r[0] & 15) + 1
        m[0x643B + x], m[0x643E + x] = r[1] ^ inv, r[2] ^ inv

    def sweep(self, x):
        m = self.m
        m[0x6432 + x] = m[0x6432 + x] - 1 & 255
        if m[0x6432 + x]:
            return
        m[0x6432 + x] = m[0x6435 + x]
        v = (m[0x6418 + x] | m[0x641B + x] << 8) + (m[0x641E + x] | m[0x6421 + x] << 8) & 0xFFFF
        m[0x6418 + x], m[0x641B + x] = v & 255, v >> 8
        if v >> 8 == m[0x6455 + x]:
            d = -(m[0x641E + x] | m[0x6421 + x] << 8) & 0xFFFF
            m[0x641E + x], m[0x6421 + x] = d & 255, d >> 8
            m[0x6455 + x] = (m[0x6455 + x] ^ 15) + 1 & 255

    def vibrato(self, x):
        m = self.m
        if m[0x6458 + x]:
            m[0x6458 + x] -= 1
            return
        for a, s in ((0x645B, 1), (0x645E, -1)):
            if m[a + x]:
                if m[a + x] == m[0x646A + x]:
                    m[0x6461 + x] = m[0x6461 + x] + m[0x6464 + x] & 255
                m[a + x] -= 1
                v = (m[0x63FD + x] | m[0x6400 + x] << 8) + s * m[0x6461 + x] & 0xFFFF
                m[0x63FD + x], m[0x6400 + x] = v & 255, v >> 8
                return
        m[0x645B + x] = m[0x645E + x] = m[0x6467 + x]
        m[0x646A + x] = m[0x6467 + x] >> 1

    def slide(self, x):
        m = self.m
        m[0x6441 + x] = m[0x6441 + x] - 1 & 255
        if m[0x6441 + x]:
            return
        m[0x6441 + x] = m[0x6444 + x]
        cur = m[0x6447 + x] | m[0x644A + x] << 8
        step = m[0x643B + x] | m[0x643E + x] << 8
        if not m[0x6450 + x]:
            cur = cur + step & 0xFFFF
        else:                                               # towards the note, the faster the farther
            to = m[0x63E7 + x] | m[0x63EA + x] << 8
            n = abs(m[0x644A + x] - m[0x63EA + x]) >> 2
            if n:
                step = step << (min(n, 6) + 1) & 0xFFFF
            if abs(cur - to) <= step:
                cur = to
            else:
                cur += step if cur < to else -step
        m[0x6447 + x], m[0x644A + x] = cur & 255, cur >> 8
