"""Towers with a sweep, a slant or legs: Solow, Grace, Citigroup."""
import numpy as np

from kit import Building, modelled, plain, rect, style

GRID = -29.24   # the way Manhattan's cross streets run


def sweep(rows, low, high, flare, half, bend):
    """How far out a wall stands at `rows` heights: `half` above `high`, `flare` more at `low`. The bend was read from the city's laser scan of 2017."""
    z = low + (high - low) * (np.arange(rows + 1) / rows) ** 1.3; return z, half + flare * (1 - (z - low) / (high - low)) ** bend


def solow():
    b = Building('Solow Building', -2106.5, 3757.4, GRID)
    glass = style('solow glass', '151515', '171b1f', '151518', bay=1.5, floor=4.05, x=(.03, .97), y=(.0, .93), gloss=1, vary=.3); stone = style('solow stone', 'd2cfc9', kind='solid'); slot = style('solow slot', '151719', '2b3034', '151515', bay=1.5, floor=4.05, x=(.12, .88), y=(.3, .95), gloss=.6)
    steel = style('solow braces', '1b1c1d', kind='solid', shine=.15); lobby = style('solow lobby', '40382f', '2a2f31', bay=5, floor=4.8, x=(.02, .98), y=(.02, .98), gloss=.6, night=.25); nine = style('nine', 'b5665b', kind='solid', shine=.05)
    w, top, eave = 38.6, 206.8, 203.; z, y = sweep(16, 6.6, 73, 6.4, 16.3, 2.5); z, y = np.r_[z, eave], np.r_[y, y[-1]]; edge = 1.1
    for s in (1, -1):
        for i in range(len(z) - 1):   # the long sides: glass that sweeps out to the street, between edges of travertine
            q = lambda a, c: [(s * a, -s * y[i], z[i]), (s * c, -s * y[i], z[i]), (s * c, -s * y[i + 1], z[i + 1]), (s * a, -s * y[i + 1], z[i + 1])]
            b.face(q(-w + edge, w - edge), glass); b.face(q(-w, -w + edge), stone); b.face(q(w - edge, w), stone)
        b.wall((-s * w, -s * y[-1]), (s * w, -s * y[-1]), eave, top, stone)
        # the ends: travertine around a tall slot with black braces
        slot_low, slot_high, h = 14., 196., 6.7; e = s * w
        for t in (1, -1): b.face([(e, t * h, 6.6)] + [(e, t * v, u) for u, v in zip(z, y)] + [(e, t * h, eave)], stone)
        b.wall((e, -s * h), (e, s * h), slot_high, eave, stone); b.wall((e, -s * h), (e, s * h), 6.6, slot_low, stone); b.wall((e, -s * y[-1]), (e, s * y[-1]), eave, top, stone); d = e - s * 1.6
        b.wall((d, -s * h), (d, s * h), slot_low, slot_high, slot); b.face([(d, -h, slot_high), (e, -h, slot_high), (e, h, slot_high), (d, h, slot_high)], stone)
        for t in (1, -1): b.face([(d, t * h, slot_low), (e, t * h, slot_low), (e, t * h, slot_high), (d, t * h, slot_high)], stone)
        for c in (145.5, 101.5, 57.5):
            for t in (1, -1): b.beam((e - s * 1.4, -h, c - t * h), (e - s * 1.4, h, c + t * h), (1., .3), steel, up=(1, 0, 0)); b.beam((e - s * 1.42, -h, c + t * h), (e - s * 1.42, h, c + t * h), (.9, .3), steel, up=(1, 0, 0))   # close to the glass, or they stand out like teeth from the side
        # the travertine gutter over the arcade, and its leaning columns
        g = y[0]; low, high = 4.6, 7.2; b.face([(-s * w, -s * (g + 1.8), low), (s * w, -s * (g + 1.8), low), (s * w, -s * (g + 2.3), high), (-s * w, -s * (g + 2.3), high)], stone); b.face([(-w, -s * (g + 2.3), high), (w, -s * (g + 2.3), high), (w, -s * (g - .1), high), (-w, -s * (g - .1), high)], stone)
        b.face([(-w, -s * (g + 1.8), low), (w, -s * (g + 1.8), low), (w, -s * 15, low), (-w, -s * 15, low)], stone); b.face([(e, -g - 1.8, low), (e, g + 1.8, low), (e, g + 2.3, high), (e, -g - 2.3, high)], stone)
        for x in np.linspace(-w + 1.2, w - 1.2, 9): b.beam((x, -s * (g + 3.4), 0), (x, -s * (g + .9), low + .2), (1.9, 2.), stone, up=(1, 0, 0))
    b.prism(rect(0, 0, 2 * w - 3, 34), 0, 4.8, lobby, False)
    inner = rect(0, 0, 2 * w - 1.6, 2 * y[-1] - 1.6); b.prism(inner[::-1], 202.4, top, stone, False); b.flat(inner, 202.4)
    for i in range(4): o = rect(0, 0, 2 * w, 2 * y[-1]); j = (i + 1) % 4; b.face([(*o[i], top), (*o[j], top), (*inner[j], top), (*inner[i], top)], stone)
    b.box(2, 0, 46, 13, 202.4, 206.2, style('solow plant', '78756e', kind='solid'))
    # the orange 9 on the 57th Street sidewalk, facing Fifth Avenue
    x, y0 = 24., -31.5; r = np.radians(np.arange(0, 361, 24)); outer = np.c_[y0 + .75 * np.sign(np.cos(r)) * abs(np.cos(r)) ** .7, 2.35 + .85 * np.sign(np.sin(r)) * abs(np.sin(r)) ** .7]; hole = np.c_[y0 + .22 * np.cos(r), 2.4 + .11 * np.sin(r)]
    for i in range(len(r) - 1):
        for t in (-.75, .75): b.face([(x + t, *outer[i]), (x + t, *outer[i + 1]), (x + t, *hole[i + 1]), (x + t, *hole[i])], nine)
        b.face([(x - .75, *outer[i]), (x + .75, *outer[i]), (x + .75, *outer[i + 1]), (x - .75, *outer[i + 1])], nine)
    b.box(x, y0 + .52, 1.5, .46, .5, 2.2, nine, nine); b.box(x, y0 + .02, 1.5, 1.45, .15, .95, nine, nine); b.box(x, y0, 1.7, 1.7, 0, .15, stone, stone); return b


def grace():
    """White travertine that sweeps out to 42nd and 43rd Street. Eight ribs run down each front, so that the curve shows from anywhere; behind them the floors are dark glass between stone bands."""
    b = Building('W. R. Grace Building', -2760.2, 2741.7, -28.84); white = 'c9c5bb'; stone = style('grace stone', white, kind='solid', shine=.04); w0, w1, top, low = -33.2, 31.6, 192.3, 7.4; eave = 184.5; z, y = sweep(12, low, 78, 9.6, 18.7, 2.5); z, y = np.r_[z, eave], np.r_[y, y[-1]]
    wall = style('grace', 'bab5aa', '15181c', 'aaa498', bay=64.8 / 49, floor=3.72, kind='bands', x=(.06, .94), y=(.33, .97), gloss=.8, vary=.8, deep=.5, start=7.4); end = style('grace end', white, '15181c', bay=4.6, floor=3.72, kind='bands', x=(.04, .96), y=(.36, .97), every=2, thick=.1, gloss=.8, deep=.5, start=7.4)
    lobby = style('grace lobby', '5d5548', '21272b', '272929', bay=3.2, floor=7.2, x=(.03, .97), y=(.02, .96), gloss=.8, vary=.3, night=.45); under = style('grace under', '948e82', kind='solid')
    ribs = np.linspace(w0, w1, 8); half, out = .62, .85   # the ribs' half width and how far they stand out: read off photographs
    for s in (1, -1):
        for i in range(len(z) - 1):
            q = lambda a, c, u, v: [(a, -s * (y[i] + u), z[i]), (c, -s * (y[i] + v), z[i]), (c, -s * (y[i + 1] + v), z[i + 1]), (a, -s * (y[i + 1] + u), z[i + 1])]
            b.face(q(w0, w1, 0, 0) if s > 0 else q(w1, w0, 0, 0), wall)
        for x in ribs:   # one rib: its front and its two sides, bending with the wall
            l, r = max(x - half, w0), min(x + half, w1)
            for i in range(len(z) - 1):
                for u, v in ((l, r),) if s > 0 else ((r, l),): b.face([(u, -s * (y[i] + out), z[i]), (v, -s * (y[i] + out), z[i]), (v, -s * (y[i + 1] + out), z[i + 1]), (u, -s * (y[i + 1] + out), z[i + 1])], stone)
                for x_ in (l, r): b.face([(x_, -s * y[i], z[i]), (x_, -s * (y[i] + out), z[i]), (x_, -s * (y[i + 1] + out), z[i + 1]), (x_, -s * y[i + 1], z[i + 1])], stone)
            b.face([(l, -s * y[-1], eave), (r, -s * y[-1], eave), (r, -s * (y[-1] + out), eave), (l, -s * (y[-1] + out), eave)], stone)
            b.box((l + r) / 2, -s * (y[0] + out - 1.), r - l, 2., 0, low, stone, stone)   # and down to the sidewalk as a pier
        b.wall(*(((w0, -s * (y[-1] + out)), (w1, -s * (y[-1] + out))) if s > 0 else ((w1, -s * (y[-1] + out)), (w0, -s * (y[-1] + out)))), eave, top, stone); b.face([(w0, -s * y[-1], eave), (w1, -s * y[-1], eave), (w1, -s * (y[-1] + out), eave), (w0, -s * (y[-1] + out), eave)], under)
        b.face([(w0, -s * (y[0] + out), low), (w1, -s * (y[0] + out), low), (w1, -s * (y[0] - 3.2), low), (w0, -s * (y[0] - 3.2), low)], under); e = w1 if s > 0 else w0
        for t in (1, -1): b.face([(e, t * (y[-1] - 5), low)] + [(e, t * v, u) for u, v in zip(z, y)] + [(e, t * (y[-1] - 5), eave)], stone)
        b.wall((e, -s * (y[-1] - 5)), (e, s * (y[-1] - 5)), low, eave, end); b.wall((e, -s * (y[-1] + out)), (e, s * (y[-1] + out)), eave, top, stone)
    c = (w0 + w1) / 2; b.prism(rect(c, 0, w1 - w0 - 1, 2 * y[0] - 6.4), 0, low, lobby, False); deep = 2 * (y[-1] + out); b.flat(rect(c, 0, w1 - w0, deep), 190.8); inner = rect(c, 0, w1 - w0 - 1, deep - 1)
    b.prism(inner[::-1], 190.8, top, stone, False); b.box(c + 9, 0, 30, 14, 190.8, 195.4, style('grace plant', '817e76', kind='solid')); return b


def citigroup():
    alum, ribbon = 'b2b4b4', '262d33'; band = style('citi', alum, ribbon, '878c8d', bay=1.6, floor=3.97, kind='bands', x=(.04, .96), y=(.46, .98), shine=.25, gloss=.9, vary=.4, start=35); skin = style('citi skin', alum, kind='solid', shine=.25, night=.12); leg = style('citi leg', 'a7aaaa', kind='solid', shine=.2); core = style('citi core', '525a5f', '2c3337', bay=3, floor=5, x=(.05, .95), y=(.05, .95)); slope = style('citi slope', '787f82', '42474a', '787f82', bay=2.4, floor=2.4, x=(.04, .96), y=(.04, .96), shine=.2, gloss=.25, vary=.3, night=.5)
    low = style('citi low', 'a0a2a2', ribbon, bay=1.6, floor=4.6, kind='bands', x=(.03, .97), y=(.4, .95)); church = style('st peter', '78736e', kind='solid')
    x0, x1, y0, y1, foot, eave, top = -44.2, 3.4, -28.6, 19., 34.8, 236.5, 283.7   # the low buildings around it are the city's own shapes
    b = modelled('Citigroup Center', 1036474, lambda z, n, c, lo, hi, a: False if hi > 45 or lo < 1 and hi > 45 or x0 - .5 < c[0] < x1 + .5 and c[1] < y1 + .3 and hi > 24 else (None if abs(n[2]) > .6 else church if c[0] < -40 and c[1] > 13 else low), cuts=[31])
    r = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); b.prism(r, foot, eave, band, False, floor=leg); front, back = y0 + 6.9, y1 - 3.8
    b.wall(r[0], r[1], eave, 246.4, skin); b.wall(r[2], r[3], eave, top, skin); b.face([(x0, y0, 246.4), (x1, y0, 246.4), (x1, front, 246.4), (x0, front, 246.4)], skin)
    b.face([(x0, front, 246.4), (x1, front, 246.4), (x1, back, top), (x0, back, top)], slope); b.face([(x0, back, top), (x1, back, top), (x1, y1, top), (x0, y1, top)], skin)
    for x in (x0, x1): b.face([(x, y0, eave), (x, y1, eave), (x, y1, top), (x, back, top), (x, front, 246.4), (x, y0, 246.4)], skin)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for x, y in ((cx, y0 + 3.8), (cx, y1 - 3.8), (x0 + 3.8, cy), (x1 - 3.8, cy)): b.box(x, y, 7.3, 7.3, 0, foot, leg, leg)
    b.box(cx, cy, 20, 20, 0, foot, core, leg); return b


def lipstick():
    red = '875a4d'; wall = style('lipstick', red, '1d2023', 'a4a29e', bay=1.5, floor=3.85, kind='bands', x=(.03, .97), y=(.42, .93), shine=.12, gloss=.8, vary=.3); foot = style('lipstick foot', '724f4a', '1d2023', bay=4.6, floor=9, x=(.16, .84), y=(.0, .95), deep=1.2); rim = style('lipstick rim', red, kind='solid', shine=.12)
    return modelled('Lipstick Building', 1038549, plain((9, foot), (72, wall), (75, rim), (103, wall), (106, rim), (134, wall), (150, rim)), cuts=[9, 72.4, 103.4, 134.6])


def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049


def buildings(): return [solow(), grace(), citigroup(), lipstick()]
