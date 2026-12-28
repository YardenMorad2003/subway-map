"""Packs numbers tighter than deflate can: yes-or-no answers, each stored in as few bits as it is surprising (a binary range coder). site/js/corner-signs.js has the other half.

Every kind of question ("place") keeps its own two running guesses, a quick one and a slow one, and their mean counts. All squares start from the same guesses, stored once.
A coder either writes to `out` or, with `out` None, only learns.
"""
QUICK, SLOW = 4, 7


class Coder:
    def __init__(self, first): self.first = first; self.p = {}; self.low, self.range, self.cache, self.hold, self.out = 0, 0xffffffff, 0, 1, bytearray()
    def bit(self, place, b):
        g = self.p.get(place)
        if g is None: v = self.first.get(place, 128) << 8; g = self.p[place] = [v, v]
        p = max(64, min(65472, (g[0] + g[1]) >> 1)); cut = (self.range >> 16) * p   # p: how likely a 1 is, of 65536
        if b: self.range = cut; g[0] += (65535 - g[0]) >> QUICK; g[1] += (65535 - g[1]) >> SLOW
        else: self.low += cut; self.range -= cut; g[0] -= g[0] >> QUICK; g[1] -= g[1] >> SLOW
        while self.range < 0x1000000: self.range = self.range << 8 & 0xffffffff; self.shift()
    def even(self, v, bits):
        """A number of which nothing can be guessed."""
        for k in range(bits - 1, -1, -1):
            self.range >>= 1
            if v >> k & 1: self.low += self.range
            while self.range < 0x1000000: self.range = self.range << 8 & 0xffffffff; self.shift()
    def tree(self, place, v, bits):
        """A number of so many bits, highest first, each guessed from those before it."""
        n = 1
        for k in range(bits - 1, -1, -1): b = v >> k & 1; self.bit(place + n, b); n = n * 2 + b
    def shift(self):
        if self.low < 0xff000000 or self.low > 0xffffffff:
            carry = self.low >> 32
            while self.hold: self.out.append((self.cache + carry) & 255); self.cache = 255; self.hold -= 1
            self.cache = self.low >> 24 & 255
        self.hold += 1; self.low = (self.low & 0xffffff) << 8
    def done(self):
        for _ in range(5): self.shift()
        return bytes(self.out[1:])   # the first byte is always 0


LETTERS = ''.join(chr(c) for c in range(35, 127) if c != 92)   # 91 letters that need no escaping in JSON


def text(b):
    """Bytes as letters, 13 bits to two of them."""
    v = n = 0; out = []
    for c in b:
        v |= c << n; n += 8
        while n >= 13: out.append(LETTERS[(v & 8191) % 91] + LETTERS[(v & 8191) // 91]); v >>= 13; n -= 13
    if n: out.append(LETTERS[v % 91] + LETTERS[v // 91])
    return ''.join(out)
