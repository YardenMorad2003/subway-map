"""Churches and two synagogues below 22nd Street: gabled halls, aisles, towers and steeples, which stood on the map as plain houses with flat walls.

Places, ridges, eaves and towers are measured in the laser scan of 2017, outlines are the city's. Stone, brick and roofs have the colour of photographs, by eye. How many windows a wall has, the stages of a tower and small pinnacles are a guess from descriptions.
"""
import numpy as np

import kit
from kit import Building, circle, rect
from lower import S, solid
from ornament import Front, dome, grown, ledge, spire
from scanned import fewer

SLATE, DARKER, GREEN, BROWN, LIGHT = '6a6e70', '585c5e', '8fb8a2', '6e6258', 'b9b0a0'
PANE = '39434a'


class Church(Building):
    def __init__(self, name, x, y, turn, stone, roof, trim=None):
        super().__init__(name, x, y, turn); self.hex = stone; self.stone, self.roof, self.trim, self.dark = solid(stone), solid(roof), solid(trim or stone), solid(PANE)

    def tall(self, eave, bay=4.4):
        """A wall with one row of tall windows between the ground and the eaves."""
        return S(self.hex, '3b444b', bay=bay, floor=next(f for f in (9., 12., 15., 18., 24., 30.) if f >= eave), x=(.32, .68), y=(.22, .7), gloss=.6, vary=.35, deep=.45)

    def hall(self, x0, y0, x1, y1, eave, ridge, along='x', low=0., at=None, side=None, end=None, roof=None, over=.4):
        """Walls under a pitched roof; the ridge runs along x or y, in the middle or at `at`."""
        side = side or self.tall(eave); end = end or self.stone; roof = roof or self.roof
        if along == 'x': s0, s1, t0, t1 = x0, x1, y0, y1; m = (y0 + y1) / 2 if at is None else at; P = lambda s, t, z: (s, t, z)
        else: s0, s1, t0, t1 = y0, y1, -x1, -x0; m = (t0 + t1) / 2 if at is None else -at; P = lambda s, t, z: (-t, s, z)
        for q, look in (([(s0, t0, low), (s1, t0, low), (s1, t0, eave), (s0, t0, eave)], side), ([(s1, t1, low), (s0, t1, low), (s0, t1, eave), (s1, t1, eave)], side),
                        ([(s0, t1, low), (s0, t0, low), (s0, t0, eave), (s0, m, ridge), (s0, t1, eave)], end), ([(s1, t0, low), (s1, t1, low), (s1, t1, eave), (s1, m, ridge), (s1, t0, eave)], end)): self.face([P(*c) for c in q], look)
        a, b = ((ridge - eave) / max(abs(m - t), .1) * over for t in (t0, t1))
        self.face([P(*c) for c in ((s0 - .1, t0 - over, eave - a), (s1 + .1, t0 - over, eave - a), (s1 + .1, m, ridge), (s0 - .1, m, ridge))], roof); self.face([P(*c) for c in ((s1 + .1, t1 + over, eave - b), (s0 - .1, t1 + over, eave - b), (s0 - .1, m, ridge), (s1 + .1, m, ridge))], roof)

    def aisle(self, x0, y0, x1, y1, low, high, up, side=None):
        """A low part whose roof leans on the hall; `up` is the side where it is high (N, E, S or W)."""
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; z = [high if (y == y1 if up == 'N' else y == y0 if up == 'S' else x == x1 if up == 'E' else x == x0) else low for x, y in p]; w = side or self.tall(low)
        for i in range(4):
            j = (i + 1) % 4
            if not (z[i] == z[j] == high): self.face([(*p[i], 0), (*p[j], 0), (*p[j], z[j]), (*p[i], z[i])], w if z[i] == z[j] else self.stone)
        self.face([(*q, h) for q, h in zip(p, z)], self.roof)

    def low(self, x0, y0, x1, y1, high, look=None): self.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, high, look or S(self.hex, '3b4246', bay=3.4, floor=3.6, x=(.3, .7), y=(.24, .78), gloss=.6, vary=.65))

    def tower(self, x, y, w, high, d=None, low=0., bells=6., look=None, open_=(.42, 1), trim=True, roof=None):
        """A square shaft with an opening for the bells on each side near its top."""
        o = rect(x, y, w, d or w); self.prism(o, low, high, look or self.stone, roof)
        for f in (Front(self, a, c) for a, c in zip(o, np.roll(o, -1, 0))):
            for u in f.spread(open_[1]): f.arch(u, f.width / open_[1] * open_[0], high - bells, high - bells * .22, self.dark, steps=4)
        if trim: ledge(self, o, high - .5, .5, .3, self.trim)
        return o

    def pins(self, outline, z, tall, w=.9, look=None):
        for x, y in grown(outline, -w / 2): spire(self, rect(x, y, w, w), z, z + tall, look or self.trim)

    def rose(self, a, c, z, r, u=None):
        """A round window in the wall from a to c."""
        f = Front(self, a, c); u = f.width / 2 if u is None else u; f.panel([(u + r * np.cos(t), z + r * np.sin(t)) for t in np.arange(10) * np.pi / 5], self.dark, .1)

    def doors(self, a, c, n, share, z1, z0=.4):
        f = Front(self, a, c); [f.arch(u, f.width / n * share, z0, z1, self.dark, steps=4) for u in f.spread(n)]


def village():
    out = []
    b = Church("St. George's Church", -2958.3, 486.9, -30.6, '8a6a58', SLATE, '9c7d68'); b.hall(-14, -14.6, 28.4, 12.2, 19.2, 31, at=-1.4)   # brownstone, two towers on Stuyvesant Square, once with spires
    for y, d in ((-11.2, 7.4), (8.6, 7.4)): o = b.tower(25.4, y, 7.2, 35.1, d=d, bells=9, open_=(.3, 2)); b.pins(o, 35.1, 1.6)
    spire(b, rect(25.4, -11.2, 4.2, 4.2), 35.1, 38.4, solid(GREEN)); b.rose((28.5, -7), (28.5, 4.8), 17.5, 3.2); b.doors((28.5, -7), (28.5, 4.8), 3, .6, 7.5)
    a = [(-14 + 8.6 * np.cos(t), -1.8 + 6.2 * np.sin(t)) for t in np.linspace(np.pi / 2, 1.5 * np.pi, 7)]; b.prism(a, 0, 17.5, b.tall(17.5, 3.4), False); b.loft([(17.5, a), (24, [(-14, -1.8)] * 7)], b.roof); b.low(-28.8, 8, -14, 14.2, 9.1); out.append(b)

    b = Church('First Presbyterian Church', -3828.2, 496, -29.2, '87695a', DARKER, '9c7d68'); b.hall(-15.3, -.5, 23.1, 20.9, 12.3, 19.6, at=10); b.hall(-10.8, -21.2, 1.8, 4, 13, 17.4, 'y')
    b.low(-26, 5.2, -15.3, 20.7, 10); b.low(1.8, -21.2, 13, -16.3, 13.4); o = b.tower(21.4, 10.2, 9.4, 39.6, bells=11, open_=(.3, 2)); b.pins(o, 39.6, 8.6, 1.7); ledge(b, o, 24, .5, .3, b.trim); [b.pins(rect(21.4, 10.2, *q), 39.6, 2.6, .8) for q in ((4, 9.4), (9.4, 4))]; out.append(b)

    b = Church('Church of the Ascension', -3861.9, 420, -28.9, '87695a', DARKER, '9c7d68'); b.hall(-18.7, -7.5, 12.4, 4.6, 16.3, 18.3, side=b.tall(16.3, 3.6)); b.aisle(-18.7, -14.2, 12.4, -7.5, 9.6, 11.6, 'N'); b.aisle(-11.1, 4.6, 12.4, 10.6, 10, 11.6, 'S')
    o = b.tower(15.4, -2.6, 7.4, 27.4, bells=8, open_=(.3, 2)); b.pins(o, 27.4, 4, 1.3); b.doors((19.1, -6.3), (19.1, 1.1), 1, .4, 6); out.append(b)

    b = Church("St. Mark's Church in-the-Bowery", -3132.5, 40.3, 4.8, 'bfae90', SLATE, 'd6ccb6'); b.hall(-13.6, -19.7, 7.2, 10.2, 11.2, 17.2, 'y'); pale = solid('d6ccb6')
    b.prism([(-12.4, -23.6), (5.5, -23.6), (5.5, -19.7), (-12.4, -19.7)], 5.2, 6.2, solid('8a6a58'), floor=b.trim); [b.prism(circle(x, -23.2, .22, 6), 0, 5.2, solid('8a6a58'), False) for x in np.linspace(-12, 5.1, 7)]
    b.hall(-7.3, 10.2, 13.7, 23.6, 10.8, 13.8); o = b.tower(-3.2, -16, 5.8, 24, low=8, bells=4.5); b.pins(o, 24, 1.6, .7); o = b.tower(-3.2, -16, 4.2, 28.8, low=24, bells=4, look=pale); b.tower(-3.2, -16, 3.2, 31.6, low=28.8, bells=2.4, look=pale); spire(b, circle(-3.2, -16, 1.6, 8, 22.5), 31.6, 43, solid('a89a86')); out.append(b)

    b = Church('Church of Our Lady of Pompeii', -4469.2, 63.6, -67.7, 'c2a27c', LIGHT, 'd8cdb8'); b.hall(-10.7, -4.4, 25.6, 10.6, 18.2, 19.6, side=b.tall(18.2, 5.2)); b.aisle(-10.7, 10.6, 19.4, 15.5, 14.4, 15.4, 'S'); b.aisle(-10.7, -8.4, 8, -4.4, 14.2, 15.2, 'N'); b.low(8, -15.4, 26.6, -4.4, 18.3)   # school and rectory behind and beside it
    b.low(-27.4, -8.4, -10.7, 13.5, 25.4); b.low(-27.4, -15.4, -10, -8.4, 28.8); f = Front(b, (26.2, -4.4), (26.2, 9.2)); f.box(0, f.width, 0, 16.4, solid('d8cdb8'), .4, .6); f.gable(-.4, f.width + .4, 16.4, 4.2, solid('d8cdb8'), .7, -.6); f.arches(3, .5, .6, 6.4, b.dark, v=.45); b.rose((26.65, -4.4), (26.65, 9.2), 11.8, 2)
    o = b.tower(22.8, 12.4, 6.4, 32.4, bells=6); ledge(b, o, 24, .5, .3, b.trim); b.pins(o, 32.4, 3, 1.1); b.prism(circle(22.8, 12.4, 2.7, 8, 22.5), 32.4, 39.6, S('c2a27c', PANE, bay=2.1, floor=7.2, x=(.28, .72), y=(.12, .8), gloss=.4, start=32.4), b.trim); dome(b, 22.8, 12.4, 2.9, 39.6, 3.6, solid(GREEN), n=8, rows=3, start=22.5); spire(b, circle(22.8, 12.4, .4, 4), 43, 46, solid(GREEN)); out.append(b)

    b = Church('St. Anthony of Padua', -4333.4, -307.7, -32.1, 'a89c8a', SLATE, 'c6bca8'); b.hall(-22, -7.5, 14, 7.5, 23.4, 29.2, side=b.tall(23.4)); b.aisle(-22, -11.2, 13.2, -7.5, 14.6, 16.4, 'N'); b.aisle(-22, 7.5, 13.2, 10.9, 14.6, 16.4, 'S')
    b.face([(-23.6, 11, 0), (-23.6, -11.3, 0), (-23.6, -11.3, 21.5), (-23.6, -8, 25), (-23.6, 0, 31.4), (-23.6, 8, 25), (-23.6, 11, 21.5)], b.stone); f = Front(b, (-23.6, 11), (-23.6, -11.3)); f.box(0, f.width, 9.6, 10.3, b.trim, .3); f.arches(3, .42, .6, 7.6, b.dark, 1.5, f.width - 1.5, v=.1); b.rose((-23.7, 11), (-23.7, -11.3), 17.8, 3)
    for z0, z1, p, q in ((21.5, 25, 11, 8), (25, 31.4, 8, 0)): [b.face([(-23.6, s * p, z0), (-22, s * p, z0), (-22, s * q, z1), (-23.6, s * q, z1)][::int(s)], b.trim) for s in (1, -1)]
    a = [(14 + 8 * np.cos(t), 7.5 * np.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 7)]; b.prism(a, 0, 23.4, b.tall(23.4), False); b.loft([(23.4, a), (29.2, [(14, 0)] * 7)], b.roof); spire(b, rect(-23, 0, .9, .3), 31.2, 33.4, b.trim); out.append(b)

    b = Church("Old St. Patrick's Cathedral", -3818.5, -713.4, -18.7, '8f8272', DARKER, 'a59a88'); b.hall(-23.4, -10.7, 23.5, 13.9, 16.2, 25.4, side=b.tall(15, 4.6)); [b.pins([(x, -10.7), (x + 2, -10.7), (x + 2, 13.9), (x, 13.9)], 14.6, 5.6, 1.8) for x in (-23.4,)]
    b.rose((-23.5, 13.9), (-23.5, -10.7), 14.4, 2.6); b.doors((-23.5, 13.9), (-23.5, -10.7), 3, .3, 7); out.append(b)

    b = Church("St. Joseph's Church (Greenwich Village)", -4283.9, 291.2, -33, 'd9cba6', BROWN, 'e6dfcc'); b.hall(-13, -10.1, 13.4, 10.1, 11.8, 15.6, side=S('d9cba6', '3b444b', bay=4.4, floor=12, x=(.32, .68), y=(.22, .7), gloss=.6, vary=.35, deep=.45)); f = Front(b, (13.4, -10.1), (13.4, 10.1))   # 1834, a Greek temple on Sixth Avenue
    f.box(0, f.width, 10, 11.8, b.trim, 2.6); f.gable(-.3, f.width + .3, 11.8, 3.8, b.trim, 2.8, -.2, b.stone, b.roof); f.columns(2, 6.4, 13.8, 1.7, .8, 10, .75, b.trim); f.box(0, 4, 0, 10, b.stone, 2.4); f.box(16.2, 20.2, 0, 10, b.stone, 2.4); out.append(b)

    b = Church("St. Veronica's Church", -4905.9, 334.3, 10.1, 'a5624c', DARKER, 'cfc3ab'); b.hall(-4, -13.6, 7, 9, 17.8, 24.2, 'y'); b.hall(-11.4, -4.6, 12.9, 3.2, 17.8, 24.4); b.low(-11.2, 3.2, -4, 11, 16.6); b.low(7, 3.2, 12.9, 13.6, 17.4)
    a = [(1.5 + 5.9 * np.cos(t), 8.6 + 5.2 * np.sin(t)) for t in np.linspace(0, np.pi, 7)]; b.prism(a, 0, 16, b.tall(15), False); b.loft([(16, a), (23.4, [(1.5, 8.6)] * 7)], b.roof)
    for x in (-7.6, 10): o = b.tower(x, -11.2, 6.2, 26.6, bells=6, open_=(.3, 2)); b.pins(o, 26.6, 3.4, 1.1); b.prism(circle(x, -11.2, 1.7, 8, 22.5), 26.6, 33.4, b.trim, None); dome(b, x, -11.2, 1.9, 33.4, 2.4, solid(SLATE), n=8, rows=2, start=22.5); spire(b, rect(x, -11.2, .4, .4), 35.6, 38, b.trim)
    b.rose((-4.4, -13.7), (7, -13.7), 14.6, 2.2); b.doors((-4.4, -13.7), (7, -13.7), 3, .6, 6); out.append(b)

    b = Church('Our Lady of Guadalupe at St. Bernard', -4583.8, 1125.8, -29, '9a8f80', DARKER, 'b5aa98'); b.hall(-10.1, -19.3, 10.4, 18.6, 14.6, 25.2, 'y', side=b.tall(15))
    for x in (-8, 8): o = b.tower(x, 16.7, 6.2, 27.6, d=5.4, bells=7, open_=(.3, 2)); b.pins(o, 27.6, 1.5, .8)
    b.rose((5, 18.7), (-5, 18.7), 15.6, 3); b.doors((5, 18.7), (-5, 18.7), 2, .6, 6.4); b.doors((11, 19.45), (5, 19.45), 1, .4, 5); b.doors((-5, 19.45), (-11, 19.45), 1, .4, 5); out.append(b)

    b = Church("St. Peter's Church (Chelsea)", -4378.7, 1552.8, -28.7, '857b6e', DARKER, 'a59a88'); b.hall(-5.4, -14.3, 14.8, 11.7, 12.3, 18.8, 'y'); o = b.tower(5, 14.5, 7, 35.1, bells=8, open_=(.3, 2)); b.pins(o, 35.1, 3.4, 1.5); ledge(b, o, 20, .5, .3, b.trim); b.doors((8.5, 18.05), (1.5, 18.05), 1, .4, 6); b.low(-14.8, -18.1, 9.8, -14.3, 4); out.append(b)

    b = Church("St. Luke in the Fields", -4814.1, 267.8, -7.1, 'a5624c', GREEN, 'cfc3ab'); b.hall(-13.4, -9.8, 16.5, 6.6, 7.8, 11, side=S('a5624c', '3b444b', bay=4.4, floor=9, x=(.32, .68), y=(.22, .7), gloss=.6, vary=.35, deep=.45)); b.tower(19.8, -1.5, 6.5, 17, bells=4, trim=True); b.low(-21.9, -16.5, -13.4, .4, 6.2); out.append(b)

    b = Church('Church of the Village (Metropolitan-Duane)', -4257, 906.8, -28.7, 'a39888', DARKER, 'b9b0a0'); b.hall(-11.3, -4.2, 15, 8.5, 13.4, 18.6); b.aisle(-11.3, -9.2, 9, -4.2, 7.4, 8.8, 'N', side=b.tall(9)); b.low(-15, -10.4, -11.3, 10.4, 13); o = b.tower(12, -7.7, 6, 25.6, bells=6, open_=(.3, 2)); spire(b, grown(o, .2), 25.6, 28.2, solid(GREEN)); b.rose((15.1, -4.2), (15.1, 8.5), 11.4, 2.4); out.append(b)
    return out


def east():
    out = []
    b = Church('Most Holy Redeemer Church', -2893, -709.1, -29, 'c9b893', SLATE, 'ddd2ba'); b.hall(-20, -20.6, 6, 14.6, 17.8, 27.6, 'y', side=b.tall(18, 5)); green = solid(GREEN)   # 1852, for long one of the tallest steeples of the city
    for x0, x1 in ((-19.6, -13.8), (-4.2, 6)): b.prism([(x0, -28.8), (x1, -28.8), (x1, -20.6), (x0, -20.6)], 0, 21.6, S('c9b893', PANE, bay=5.8, floor=12, x=(.36, .64), y=(.3, .75), gloss=.4), False); o = [(x0 - .3, -29.1), (x1 + .3, -29.1), (x1 + .3, -20.4), (x0 - .3, -20.4)]; b.prism(o, 21.6, 22.4, b.trim, False); b.loft([(22.4, o), (24.6, grown(o, -2.6))], green, green)
    o = b.tower(-9, -23.9, 9.6, 46.4, bells=10); [ledge(b, o, z, .8, .5, b.trim) for z in (22, 34)]; b.pins(o, 46.4, 3, 1.4); b.prism(circle(-9, -23.9, 4, 8, 22.5), 46.4, 51, S('c9b893', PANE, bay=3.1, floor=4.6, x=(.3, .7), y=(.14, .84), gloss=.4, start=46.4), b.trim); dome(b, -9, -23.9, 4.3, 51, 6.2, green, n=8, rows=4, top=.3, start=22.5)
    b.prism(circle(-9, -23.9, 1.2, 8, 22.5), 57, 60.4, b.trim, False); spire(b, circle(-9, -23.9, 1.5, 8, 22.5), 60.4, 64.6, green); b.rose((-13.8, -28.75), (-4.2, -28.75), 29, 1.8); b.doors((-13.8, -28.75), (-4.2, -28.75), 1, .36, 8)
    b.low(-19.4, 14.6, 5.5, 29.1, 18.6); b.low(6, -29.1, 16.1, -20.6, 6); b.low(6, 6.6, 16.1, 17.2, 9.6); b.low(5.5, 24.3, 22.4, 29.1, 6.8); out.append(b)

    b = Church("St. George Ukrainian Catholic Church", -3359.5, -176.7, -28.9, 'cdbf9f', GREEN, 'ddd2ba'); wall = S('cdbf9f', PANE, bay=5.4, floor=15, x=(.36, .64), y=(.2, .74), gloss=.5, vary=.3, deep=.4); b.prism([(-11.3, -8.6), (11.3, -8.6), (11.3, 13.6), (-11.3, 13.6)], 0, 14.8, wall, b.roof)   # 1977, a copper dome on a cross of gables
    b.hall(-5.4, -13.4, 5.4, 17, 14.8, 18.2, 'y', side=wall); b.hall(-11.4, -3.4, 11.4, 8, 14.8, 18.2, low=10, side=wall); b.low(-11.3, -17, 10.8, -8.6, 5.4); b.prism(circle(0, 2.4, 7.7, 16), 15, 21, S('cdbf9f', PANE, bay=3.02, floor=6, x=(.24, .76), y=(.3, .84), gloss=.5, start=15), False); b.prism(circle(0, 2.4, 8.1, 16), 20.6, 21.3, b.trim, False)
    dome(b, 0, 2.4, 7.9, 21.3, 7.6, b.roof, n=16, rows=5, top=.12); b.prism(circle(0, 2.4, 1, 6), 28.6, 30.4, b.trim, False); spire(b, circle(0, 2.4, 1.2, 6), 30.4, 33, b.roof)
    for x in (-9.8, 9.8): b.prism(rect(x, 15.2, 3, 3.2), 0, 15.4, b.stone, None); dome(b, x, 15.2, 1.6, 15.4, 1.9, b.roof, n=8, rows=3)
    b.rose((5.4, 17.05), (-5.4, 17.05), 12, 1.7); b.doors((5.4, 17.05), (-5.4, 17.05), 3, .5, 5.4); out.append(b)

    b = Church('St. Nicholas of Myra Church', -2756.7, -239.3, -28.7, '9c5a48', SLATE, 'cfc3ab'); b.low(-17, -7.4, 17, 4.8, 15.8, b.tall(18, 3.6)); b.hall(-13.2, -8, -2.4, 8, 15.4, 18.6, 'y', side=b.tall(18, 3.6)); b.hall(10.4, -8, 17, 8, 17, 23.2, 'y', side=b.tall(18, 3.6)); o = b.tower(7.4, 5.4, 5.6, 25.4, d=5.2, bells=5, open_=(.3, 2)); spire(b, grown(o, .3), 25.4, 34.8, b.roof)
    b.rose((17, 8.05), (10.4, 8.05), 14, 1.6); b.rose((-2.4, 8.05), (-13.2, 8.05), 11, 2.4); out.append(b)

    b = Church('St. Stanislaus Church', -2929.1, -356.9, -29, 'c9b48f', GREEN, 'ddd2ba'); b.hall(-8.2, -10, 1.8, 14.4, 14.8, 19.4, 'y'); b.aisle(-11.2, -10, -8.2, 14.4, 7.8, 9.2, 'E', side=b.tall(9)); b.aisle(1.8, -10, 4.6, 14.4, 7.8, 9.2, 'W', side=b.tall(9)); b.prism([(-11.2, -14.4), (4.6, -14.4), (4.6, -10), (-11.2, -10)], 0, 14, S('c9b48f', PANE, bay=5.2, floor=15, x=(.34, .66), y=(.3, .75), gloss=.4), b.roof)
    o = b.tower(-3.3, -12, 4.6, 26, bells=6); b.pins(o, 26, 3, .9); spire(b, circle(-3.3, -12, 2, 8, 22.5), 26, 35, b.roof); out.append(b)

    b = Church("St. Brigid's Church", -2589.2, -511.4, -28.9, 'cbbfa8', DARKER, 'ddd2ba'); b.hall(-13.4, -7.1, 14.9, 14.7, 12.8, 22, side=b.tall(12.8, 4))
    for y in (-5, 12.6): o = b.tower(-12.8, y, 4.4, 22.5, bells=5); b.pins(o, 22.5, 1.6, .8)
    b.rose((-13.5, 10.4), (-13.5, -2.8), 13.4, 2.2); b.doors((-13.5, 10.4), (-13.5, -2.8), 3, .5, 5.6); b.low(-13, -14.7, 10.5, -8.4, 9.4); out.append(b)

    b = Church('Immaculate Conception Church', -2723.3, 90.6, -29, 'c9b99a', DARKER, 'ddd2ba'); b.hall(-4.8, -19, 7, 17.3, 10.4, 16.2, 'y', side=b.tall(12, 4)); b.hall(-10, -14, 10.1, -5, 11.8, 16.4); b.low(-9.9, -5, -4.8, 18, 7.8); b.low(7, -5, 9.6, 11.6, 7.6); a = [(1.1 + 5.9 * np.cos(t), -19 + 4 * np.sin(t)) for t in np.linspace(np.pi, 2 * np.pi, 6)]; b.prism(a, 0, 10.4, b.tall(12, 4), False); b.loft([(10.4, a), (16.2, [(1.1, -19)] * 6)], b.roof)   # 1896, in the manner of French castles
    o = b.tower(6.7, 14.6, 5.6, 27.6, bells=7, open_=(.32, 2)); b.pins(o, 27.6, 3.4, 1.1); spire(b, circle(6.7, 14.6, 2.6, 8, 22.5), 27.6, 34.6, solid(GREEN)); out.append(b)

    b = Church('Ukrainian Autocephalous Orthodox Church (336 East 14th Street)', -2845.4, 166.8, -28.9, 'cfc8b8', LIGHT); b.hall(-7.5, -6, 7.3, 15.6, 12.2, 16.2, 'y'); b.low(-8.6, -15.6, 7.3, -6, 11.7); b.tower(0, 13.8, 3.4, 18, low=12, bells=3); spire(b, rect(0, 13.8, 3.8, 3.8), 18, 21, solid(GREEN)); b.doors((9, 15.65), (-9, 15.65), 3, .4, 6); out.append(b)

    b = Church('Our Lady of Sorrows Church', -2739.5, -1206.7, -21.3, '9c5a48', BROWN, 'cfc3ab'); b.hall(-15.3, -9.7, 11.6, 10.5, 13.2, 21.2, at=0, side=b.tall(12)); b.prism(circle(-1.4, 0, 6.6, 8, 22.5), 14, 19.4, b.stone, False); spire(b, circle(-1.4, 0, 7, 8, 22.5), 19.4, 27, b.roof, point=.06)
    o = b.tower(11.6, 0, 6.6, 25.6, bells=6, open_=(.3, 2)); spire(b, grown(o, .3), 25.6, 31, solid(GREEN)); [(b.prism(rect(12.9, y, 4.4, 4.4), 0, 16, b.stone, None), spire(b, rect(12.9, y, 4.8, 4.8), 16, 19, solid(GREEN))) for y in (-8.3, 8.3)]; out.append(b)
    return out


def downtown():
    out = []
    b = Church('Church of the Transfiguration', -4145.2, -1707.3, 5.8, '8a7a68', GREEN, 'a5856c'); b.hall(-11.8, -10, 12.7, 10, 14.4, 19.2, side=b.tall(15)); o = b.tower(10, 0, 6.4, 24.8, bells=5); o = b.tower(10, 0, 4.6, 31, low=24.8, bells=5.4); spire(b, circle(10, 0, 2.6, 8, 22.5), 31, 38.6, b.roof); [b.doors((12.8, y), (12.8, y + 6.6), 1, .4, 7) for y in (-9.9, 3.3)]; out.append(b)
    b = Church('Church of the Sea and Land', -3781.8, -1866.1, 6.2, '857b6e', BROWN, 'a5856c'); b.hall(-12.5, -10.3, 12.5, 10.3, 12.2, 18.8, side=b.tall(12)); o = b.tower(8.7, 0, 6.2, 24.8, bells=5); b.pins(o, 24.8, 1.2, .8); b.doors((12.6, -10.3), (12.6, 10.3), 3, .3, 6.4); out.append(b)
    b = Church("St. Teresa's Church", -3418.1, -1826.6, 6, '8f8272', DARKER, 'a59a88'); b.hall(-14.9, -10.5, 12.7, 10.5, 13.2, 21.4, side=b.tall(15)); o = b.tower(11.8, .4, 6, 37, bells=8, open_=(.3, 2)); b.pins(o, 37, 3.2, 1.2); [ledge(b, o, z, .4, .25, b.trim) for z in (14, 26)]; out.append(b)
    b = Church('St. Augustine\'s Church', -2803.5, -1803.6, 5.1, '8f8272', DARKER, 'a59a88'); b.hall(-10.3, -11.4, 10.3, 17.2, 10, 15.1, 'y', side=b.tall(12)); o = b.tower(0, 14.4, 6.2, 19.5, bells=5); b.low(-4.6, -17.2, 10.3, -11.4, 9); b.doors((10.3, 17.55), (-10.3, 17.55), 3, .24, 6); out.append(b)
    b = Church('Bialystoker Synagogue', -2815.5, -1602.4, -21.6, '8f8272', SLATE, 'a5856c'); b.hall(-8.7, -10.4, 13.4, 6.8, 11.6, 16.2, side=b.tall(12)); b.doors((13.45, -10.4), (13.45, 6.8), 3, .3, 4.6); b.doors((13.45, -10.4), (13.45, 6.8), 3, .3, 10.4, 6); out.append(b)
    b = Church('Eldridge Street Synagogue', -3671.6, -1694.9, -21.8, 'cdb08a', DARKER, 'd8b592'); b.hall(-10.9, -8.2, 11.9, 8.2, 12.4, 21.4, side=b.tall(12.4)); f = Front(b, (-11.9, 8.2), (-11.9, -8.2)); f.box(0, 4, 0, 18, b.stone, 0, -1.4); f.box(12.4, 16.4, 0, 18, b.stone, 0, -1.4)   # 1887: horseshoe arches, a rose window and small minarets on the roof line
    b.face([(-11.9, 4.2, 0), (-11.9, -4.2, 0), (-11.9, -4.2, 18.6), (-11.9, 0, 22.4), (-11.9, 4.2, 18.6)], b.stone); [spire(b, rect(-11.4, y, .8, .8), z, z + 2.6, b.trim) for y, z in ((-7.6, 18), (-4.4, 18.4), (4.4, 18.4), (7.6, 18))]; b.rose((-11.95, 8.2), (-11.95, -8.2), 14.2, 2.5); b.doors((-11.95, 8.2), (-11.95, -8.2), 4, .5, 4.6); out.append(b)
    b = Church('Most Precious Blood Church', -4129.5, -1357.6, -25.1, 'b9ab94', DARKER, 'cfc3ab'); b.hall(-13.5, -4.8, 15, 4.8, 17.4, 19.9, side=b.tall(18, 3.8)); b.aisle(-13.5, 4.8, 15, 9.7, 11, 12.4, 'S', side=b.tall(12, 3.8)); b.aisle(-13.5, -9.5, 15, -4.8, 15.4, 16.2, 'N', side=b.tall(18, 3.8)); [b.pins(b.tower(x, y, w, 20, d=5.6, bells=4), 20, 1.4, .8) for x, y, w in ((-12, 8.8, 5.6), (-10, -8.8, 9.6))]; out.append(b)
    b = Church("St. Joseph's Church (Catherine Street)", -3930.8, -2044.6, 6.2, 'c2a27c', SLATE, 'ddd2ba'); p = [(-13.8, -10.5), (15.7, -10.5), (15.7, 10.5), (-15.6, 10.5)]; b.prism(p, 0, 21.4, S('c2a27c', PANE, bay=5.2, floor=24, x=(.34, .66), y=(.24, .7), gloss=.5, deep=.4), None); b.box(-12, 0, 3.6, 11, 0, 24.4, b.stone, b.trim)
    for x, y in ((-12.6, 7.7), (-10.9, -7.7)): o = b.tower(x, y, 5.8, 30.4, bells=6); dome(b, x, y, 2.9, 30.4, 5.4, solid(GREEN), n=8, rows=4, top=.16, start=22.5); spire(b, rect(x, y, .8, .8), 35.6, 38.4, b.trim)
    b.doors((-14.6, 5), (-14, -5), 1, .4, 8); out.append(b)

    # Greek temples of the 1830s and 40s: a gable over columns
    def temple(name, x, y, turn, box, eave, ridge, stone, roof, end, n, r, deep, at=None, trim=None):
        b = Church(name, x, y, turn, stone, roof, trim or stone); b.hall(*box, eave, ridge, 'y' if end in 'NS' else 'x', at=at, side=b.tall(eave)); x0, y0, x1, y1 = box; f = Front(b, *dict(S=((x0, y0), (x1, y0)), W=((x0, y1), (x0, y0)), E=((x1, y0), (x1, y1)), N=((x1, y1), (x0, y1)))[end]); w = f.width
        f.box(0, w, eave - 2, eave, b.trim, deep); f.gable(-.4, w + .4, eave, ridge - eave, b.trim, deep + .4, -.2, b.stone, b.roof); f.columns(n, w * (.5 - .42 * (n > 2) - .16 * (n < 3)), w * (.5 + .42 * (n > 2) + .16 * (n < 3)), deep - r - .3, .9, eave - 2, r, b.trim); f.box(0, w, 0, .9, b.trim, deep + .6)
        if n < 3: f.box(0, w * .27, 0, eave - 2, b.stone, deep - .2); f.box(w * .73, w, 0, eave - 2, b.stone, deep - .2)
        return b
    out.append(temple("St. Peter's Church (Barclay Street)", -5032.6, -1957, -32.3, (-13.3, -14.4, 13.3, 18.4), 16.4, 20.2, 'a8a196', BROWN, 'S', 6, .85, 4, trim='b9b3a8'))
    b = temple("St. James Church", -4095.2, -1973.3, 8.4, (-16.6, -11, 10, 11.4), 15.2, 18.7, '8a6a58', LIGHT, 'W', 2, .8, 1.6, trim='9c7d68'); b.low(10, -4, 18.4, 15.2, 9.8); out.append(b)
    b = temple("Mariners' Temple", -4029.8, -1889.7, 12.2, (-17.4, -12.9, 7.6, 10), 14.4, 18, '8f8272', DARKER, 'W', 2, .8, 1.8, trim='a59a88'); b.low(7.6, -11, 17.4, 12, 9.3); out.append(b)
    return out


def buildings():
    first = len(kit.STYLES); return fewer(village() + east() + downtown(), first)
