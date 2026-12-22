"""Music and effects as POKEY values, worked out beforehand and packed.

Three streams per tune: voice 1 on channels 1+2 joined (16 bits at 1.79 MHz: the bass needs it), 2 and 3 on
channels 3 and 4 (64 kHz). An effect takes channel 4, as in the original it takes voice 3. One record per 1/50 s:

  00-3F  n+1 records without changes
  40-4F  volume, tone          50-5F  volume, noise
  60-6F  volume, tone, pitch   70-7F  volume, noise, pitch       (pitch: 2 bytes in voice 1, low first)
  80     pitch alone
  81-BF  play again the n-$80 records that are at the address that follows
  C0     go on at the address that follows
  C1     end
"""
from math import pi, sin

from music import DATA, Player

CLOCK = 985248 / 2 ** 24                                    # Hz per unit of the SID's frequency (PAL)
MACHINE = 1789772.5
SLOW = MACHINE / 28
ATTACK = [2, 8, 16, 24, 38, 56, 68, 80, 100, 250, 500, 800, 1000, 3000, 5000, 8000]
EFFECTS = 0x17
SUB = 5                                                     # steps of the envelope per tick


class Envelope:
    def __init__(self):
        self.v, self.gate, self.up = 0.0, 0, False

    def tick(self, gate, ad, sr):
        """loudest level during the tick, 0-1"""
        if gate and not self.gate:
            self.up = True
        self.gate = gate
        top, dt, sus = self.v if not self.up else 0, 20 / SUB, (sr >> 4) / 15
        for _ in range(SUB):
            if not gate:
                self.v -= self.v * min(1, dt * 1.6 / ATTACK[sr & 15])
            elif self.up:
                self.v += dt / ATTACK[ad >> 4]
                if self.v >= 1:
                    self.v, self.up = 1.0, False
            elif self.v > sus:
                self.v = max(sus, self.v - self.v * min(1, dt * 1.6 / ATTACK[ad & 15]))
            top = max(top, self.v)
        return top


def convert(regs, env, wide):
    """(volume and kind, pitch) for the 7 registers of a voice"""
    f = (regs[0] | regs[1] << 8) * CLOCK
    c = regs[4]
    v = env.tick(c & 1, regs[5], regs[6])
    noise = c & 0x80
    if not c & 0xF0 or c & 8:
        return 0, None
    if noise:
        v *= 0.7
    elif c & 0x40:                                          # a thin pulse sounds weaker
        v *= 0.55 + 0.45 * sin(pi * ((regs[2] | (regs[3] & 15) << 8) / 4096))
    else:
        v *= 0.75
    v = round(v * 15)
    if not noise and f < 28 or not v:
        return 0, None
    if noise:
        f *= 8                                              # the SID's noise steps 16 times per cycle
    if wide:
        n = min(65535, max(0, round(MACHINE / (2 * f) - 7))) if f else 65535
    else:
        n = min(255, max(0, round(SLOW / (2 * f) - 1))) if f else 255
    return (0x10 if noise else 0) | v, n


def records(states, wide):
    """one record per change; states: list of (volume and kind, pitch or None)"""
    out, vol, pitch, wait = [], None, None, 0

    def flush():
        nonlocal wait
        while wait:
            k = min(wait, 64)
            out.append(bytes([k - 1]))
            wait -= k
    for c, n in states:
        b = b'' if n is None or n == pitch else n.to_bytes(2 if wide else 1, 'little')
        if c == vol and not b:
            wait += 1
            continue
        flush()
        out.append((bytes([0x80]) if c == vol else bytes([(0x60 if b else 0x40) + c])) + b)
        vol, pitch = c, pitch if n is None else n
    flush()
    return out


class Packer:
    """Writes the streams in the free places of the banks, [(position in the ROM, size)]: a stream that does not fit goes on in
    the next place (0xE0 + bank, address). A stream repeats what it has already said in the same place (0x80 + n, address)."""
    def __init__(self, rom, places):
        self.rom, self.places = rom, [list(p) for p in sorted(places, key=lambda p: -p[1])]
        self.used = 0
        self.forget()

    def forget(self):
        self.recs, self.grams = [], {}                      # records written as they are: (address, record), None between runs

    def here(self):
        a = self.places[0][0]
        return a // 0x4000, 0x8000 + a % 0x4000

    def write(self, d):
        a, _ = self.places[0]
        self.rom[a:a + len(d)] = d
        self.places[0][0] += len(d)
        self.places[0][1] -= len(d)
        self.used += len(d)

    def far(self, to):
        self.write(bytes([0xE0 + to[0], to[1] & 255, to[1] >> 8]))

    def room(self):
        """for one thing more and the jump to another place"""
        if self.places[0][1] < 6:
            old = self.places[0]
            assert len(self.places) > 1, 'the music does not fit'
            a = self.places[1][0]
            self.far((a // 0x4000, 0x8000 + a % 0x4000))
            assert old[1] >= 0
            self.places.pop(0)
            self.forget()

    def stream(self, recs):
        self.room()
        start = self.here()
        self.recs.append(None)
        i = 0
        while i < len(recs):
            self.room()
            best, at = 0, None
            for k in self.grams.get(tuple(recs[i:i + 3]), ()):
                n = 3
                while n < 63 and i + n < len(recs) and k + n < len(self.recs) and self.recs[k + n] and self.recs[k + n][1] == recs[i + n]:
                    n += 1
                if n > best:
                    best, at = n, self.recs[k][0]
            if best and sum(map(len, recs[i:i + best])) > 3:
                self.recs.append(None)
                self.write(bytes([0x80 + best, at & 255, at >> 8]))
                i += best
            else:
                self.recs.append((self.here()[1], recs[i]))
                self.write(recs[i])
                if len(self.recs) >= 3 and None not in self.recs[-3:]:
                    self.grams.setdefault(tuple(x[1] for x in self.recs[-3:]), []).append(len(self.recs) - 3)
                i += 1
        self.recs.append(None)
        return start

    def voice(self, first, again):
        """a voice of a tune: its start; the part that repeats has everything set"""
        self.forget()
        start = self.stream(first)
        loop = self.stream(again)
        self.room()
        self.far(loop)
        return start

    def once(self, recs):
        start = self.stream(recs)
        self.room()
        self.write(b'\xC1')
        return start


def tune(image, n, data=DATA):
    """states of the three voices, and the tick to go back to"""
    p = Player(image, data)
    m = p.m
    p.tune(n)
    env, out, seen, back = [Envelope() for _ in range(3)], [[], [], []], {}, None
    passes = 0
    while True:
        p.tick()
        for x in range(3):
            out[x].append(convert(p.sid[7 * x:7 * x + 7], env[x], x == 0))
        if m[0x63F9] == 1 and m[0x6385] == 0:
            q = m[0x6380]
            if q in seen:                                   # the second time round is the one that repeats
                passes += 1
                if passes == 1:
                    seen = {q: len(out[0])}
                    continue
                return out, seen[q]
            seen[q] = len(out[0])


def effect(image, n):
    p = Player(image)
    p.tune(3)
    for _ in range(12):
        p.tick()
    p.effect(n)
    env, out = Envelope(), []
    while p.m[0x63CB]:
        p.tick()
        out.append(convert(p.sid[14:21], env, False))
    a = next((i for i, s in enumerate(out) if s[0] & 15), 0)
    b = max((i for i, s in enumerate(out) if s[0] & 15), default=0)
    return out[a:b + 1]
