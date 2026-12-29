"""Bridges whose middle is lifted between two towers, which stood there as bare roads or not at all: Marine Parkway (Gil Hodges), Roosevelt Island, and the railroad's over the Arthur Kill beside the Goethals, the longest of its kind.

Where the towers and trusses stand is read off the city's aerial photo of 2016 to about a metre. How high they are follows from the published clearance below the lifted span; the height of the trusses, the bracing and the paint
are by eye. The roads themselves are drawn by site/js/bridges.js. The railroad's span is left up, as it is most of the time.
"""
import numpy as np

from boroughs import bare
from kit import Building, circle


class Lift:
    def __init__(self, name, a, c, paint, wide):
        a, c = np.asarray(a, float), np.asarray(c, float); m = (a + c) / 2; d = c - a; self.half = np.hypot(*d) / 2; self.wide = wide; self.b = Building(name, *m, float(np.degrees(np.arctan2(d[1], d[0])))); self.steel, self.stone = bare(paint), bare('a39e94')

    def bar(self, p, q, w):
        """Four sides of a bar; its ends are hidden in others."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = (q - p) / np.linalg.norm(q - p); s = np.cross(d, (0, 0, 1) if abs(d[2]) < .95 else (1, 0, 0)); s /= np.linalg.norm(s); u = np.cross(s, d); w = np.broadcast_to(w, 2) / 2; c = [s * i * w[0] + u * j * w[1] for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for i in range(4): self.b.face([p + c[i], p + c[(i + 1) % 4], q + c[(i + 1) % 4], q + c[i]], self.steel)

    def truss(self, s0, s1, low, high, panels, w=.8):
        """Two trusses from s0 to s1 along the bridge, with struts across the top; low and high may bend: functions of the place along it, 0 to 1."""
        lo, hi = (f if callable(f) else (lambda t, f=f: f) for f in (low, high)); t = np.linspace(0, 1, panels + 1); s = s0 + (s1 - s0) * t
        for y in (-self.wide / 2, self.wide / 2):
            for i in range(panels):
                a, c = (s[i], y), (s[i + 1], y); L, M, H, K = lo(t[i]), lo(t[i + 1]), hi(t[i]), hi(t[i + 1]); self.bar((*a, L), (*c, M), (w, w * 1.3)); self.bar((*a, H), (*c, K), (w, w * 1.2)); self.bar((*a, L), (*a, H), w * .7); self.bar((*a, L), (*c, K), w * .8) if i % 2 else self.bar((*a, H), (*c, M), w * .8)
            self.bar((s1, y, lo(1)), (s1, y, hi(1)), w * .7)
        for i in range(panels + 1): self.bar((s[i], -self.wide / 2, hi(t[i])), (s[i], self.wide / 2, hi(t[i])), w * .6)
        for i in range(0, panels, 2): j = min(i + 1, panels); self.bar((s[i], -self.wide / 2, hi(t[i])), (s[j], self.wide / 2, hi(t[j])), w * .45); self.bar((s[i], self.wide / 2, hi(t[i])), (s[j], -self.wide / 2, hi(t[j])), w * .45)

    def tower(self, s, deck, top, deep, house, clear=7.):
        """Four posts that lean together, braced on all sides, on a pier of stone; `house` metres of machine room on top."""
        w = self.wide / 2 + 1.2; q = lambda i, j, z: (s + i * deep / 2 * (1 - .35 * max(0, z - deck) / (top - deck)), j * w, z); self.b.prism([(s - deep * .8, -w - 2.5), (s + deep * .8, -w - 2.5), (s + deep * .8, w + 2.5), (s - deep * .8, w + 2.5)], -1, min(5., deck - 3), self.stone, self.stone); foot = min(5., deck - 3); n = 4; z = [foot, *np.linspace(deck + clear, top, n)]
        for i in (-1, 1):
            for j in (-1, 1): self.bar(q(i, j, foot), q(i, j, top), 1.3)
        for a, c in zip(z, z[1:]):
            for j in (-1, 1): self.bar(q(-1, j, a), q(1, j, c), .5); self.bar(q(1, j, a), q(-1, j, c), .5); self.bar(q(-1, j, c), q(1, j, c), .7)
            for i in (-1, 1): self.bar(q(i, -1, c), q(i, 1, c), (.7, 1.4)); a > foot and (self.bar(q(i, -1, a), q(i, 1, c), .5), self.bar(q(i, 1, a), q(i, -1, c), .5))
        d = deep * .42; self.b.prism([(s - d, -w - .8), (s + d, -w - .8), (s + d, w + .8), (s - d, w + .8)], top, top + house, self.steel, self.steel)
        for y in (-w - 7, w + 7): self.b.prism(circle(s, y, 3.6, 8), -1, 3.4, self.stone, self.stone)   # what keeps ships off


def gil_hodges():
    """Marine Parkway: three spans of the same length, the towers with a curved head."""
    l = Lift('Marine Parkway Bridge', (5463.6, -17307), (5538, -17468), '9fb0b6', 15.4); h = l.half; l.truss(-h + 5, h - 5, 17.4, 29.6, 12); l.truss(-h - 163, -h - 5, 17.2, 29.6, 12); l.truss(h + 5, h + 163, 16.8, 29.6, 12)
    for s in (-h, h):
        l.tower(s, 19.4, 62, 10, 2.4)
        for y in (-5.2, 5.2): l.b.loft([(z, [(s + x * (1 - k), y + v * 2.2 * (1 - k * .6)) for x, v in ((-4, -1), (4, -1), (4, 1), (-4, 1))]) for z, k in ((64.4, 0), (67.4, .1), (69.4, .45), (70, .9))], l.steel, l.steel)
    for s in (-h - 164, h + 164): l.b.prism([(s - 2.5, -9), (s + 2.5, -9), (s + 2.5, 9), (s - 2.5, 9)], -1, 15.4, l.stone, l.stone)
    return l.b


def roosevelt_island():
    l = Lift('Roosevelt Island Bridge', (295.3, 3758), (405, 3680), '8a4e48', 12.4); h = l.half; l.truss(-h + 4, h - 4, 12, 21.5, 11, .7)
    for s in (-h, h): l.tower(s, 13.6, 48, 8.5, 4)
    return l.b


def arthur_kill():
    """One track to Staten Island's docks and trash trains, 41 metres up between trains."""
    l = Lift('Arthur Kill Lift Bridge', (-20833, -10230.5), (-20664, -10302), '97a3ab', 8.6); h = l.half; l.truss(-h + 5, h - 5, 41, lambda t: 51 + 7 * np.sin(np.pi * t) ** .8, 14, .9); b = l.b
    b.prism([(-h + 5, -3), (h - 5, -3), (h - 5, 3), (-h + 5, 3)], 40.6, 41.6, l.steel, l.steel, l.steel); l.truss(-h - 56, -h - 4, 8, 16, 5, .7)
    for s0, s1 in ((-h - 56, -h - 4), (-h - 130, -h - 56), (h + 4, h + 95)): b.prism([(s0, -3.4), (s1, -3.4), (s1, 3.4), (s0, 3.4)], 7.6, 9, l.steel, None, l.steel)
    for a, c in ((h + 95, h + 180), (-h - 130, -h - 205)): b.face([(a, -3.4, 9), (a, 3.4, 9), (c, 3.4, .2), (c, -3.4, .2)], None); [b.face([(a, y, 0), (c, y, 0), (c, y, .2), (a, y, 9)], l.stone) for y in (-3.4, 3.4)]   # down to the ground; how is made up
    for s in (-h, h): l.tower(s, 9, 62, 9.5, 4.5, 8)
    for s in (*np.arange(-h - 125, -h - 50, 22), *np.arange(h + 26, h + 95, 22)): b.prism([(s - 1, -3), (s + 1, -3), (s + 1, 3), (s - 1, 3)], -1, 7.6, l.stone, False)
    return b


def buildings():
    out = [gil_hodges(), roosevelt_island(), arthur_kill()]
    for b in out: b.thrifty = True   # they may share rows of the table of walls, see build.py
    return out
