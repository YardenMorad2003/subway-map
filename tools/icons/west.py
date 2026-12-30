"""The far West Side: Hudson Yards, Manhattan West, the Spiral, the leaning pyramid of 57th Street, Gehry's sails.

Each glass tower has a dark tone of its own (the Spiral charcoal, 10 Hudson Yards grey-green, 30 and 15 lighter grey, One Manhattan West blue-grey), chosen by eye and not measured: with the same clear glass everywhere they all took the blue of the sky."""
import numpy as np

from kit import Building, circle, drawn, modelled, place, plain, rect, style

GRID = -29.24


def folded(b, x0, x1, y0, y1, low, tops, look, roof):
    """A box whose roof folds along a diagonal: `tops` are the heights of the corners, starting south-west."""
    p = rect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)
    for i in range(4): j = (i + 1) % 4; b.face([(*p[i], low), (*p[j], low), (*p[j], tops[j]), (*p[i], tops[i])], look)
    a, c, d, e = [(*p[i], tops[i]) for i in range(4)]; b.face([a, c, e], roof); b.face([c, d, e], roof)


def yards10():
    b = Building('10 Hudson Yards', *place(40.75255, -74.00137), GRID); glass = style('yards10', '5f6362', '414847', '4e5352', bay=1.52, floor=4.1, x=(.04, .96), y=(.2, .98), shine=.3, gloss=.7, vary=.3); top = style('yards10 roof', '808688', '424749', kind='net', bay=6, every=5, thick=.12, shine=.2, gloss=.4)   # heights and steps from the scan of 2017
    folded(b, -21.5, 21.5, -20.5, 20.5, 0, (233, 248, 232, 269), glass, top); b.box(.5, 27, 34, 13, 0, 215, glass); b.box(-32.5, 10, 19, 46, 0, 149, glass); b.box(-30, -16.5, 25, 7, 0, 96, glass); b.box(-45, 0, 6, 24, 0, 95, glass); return b


def yards30():
    b = Building('30 Hudson Yards', -4279, 2648.6, GRID); glass = style('yards30', '6a6f71', '465058', '596064', bay=1.52, floor=4.2, x=(.04, .96), y=(.18, .98), shine=.35, gloss=.8, vary=.3); mall = style('yards30 mall', '9f9c97', '353e44', bay=9, floor=11, x=(.06, .94), y=(.3, .9), shine=.15, gloss=.7); deck = style('edge', 'a2a6a8', kind='solid', shine=.35); rail = style('edge glass', '525c60', '515c62', kind='bands', bay=1.5, floor=3, x=(.02, .98), y=(0, .96), shine=.8, gloss=1); top = 'yards10 roof'
    folded(b, -57, -18.5, -2, 39.3, 0, (352, 387, 352, 372), glass, top)   # which corner of the roof is highest is a guess
    b.prism([(-18.5, 32), (9.8, 32), (9.8, 39), (-18.5, 39.3)], 0, 330, glass); b.prism([(-50.7, -17.8), (16.5, -17), (17, 32), (-18.5, 32), (-18.5, -2.5), (-50.7, -2.5)], 0, 310, glass)
    b.prism([(16.5, -16.9), (39.7, -16.8), (49.5, -16.5), (49.5, 0), (54.8, 0), (54.5, 24.6), (39.5, 24.4), (51.8, 39.5), (22.3, 39.5), (22.3, 32), (17, 32)], 0, 131, glass)
    b.prism([(-63.5, -108), (-57, -122.3), (56.7, -122.2), (56.6, -3), (49.5, -16.6), (-50.7, -17.9), (-60, -8)], 0, 34, mall)
    d = np.array([(-47.2, -8.1), (12, -9.4), (-11.7, 30)]); b.prism(d, 331, 335, deck, deck, floor=deck)   # Edge, the open deck that sticks out of the tower
    for i in range(3): j = (i + 1) % 3; b.wall(d[i], d[j], 335, 337.8, rail)
    return b


def yards35():
    stone = 'b4ab9c'; look = style('yards35', stone, '3b4042', 'a49a8b', bay=3.2, floor=4.3, x=(.16, .98), y=(.2, .98), shine=.05, gloss=.65, vary=.35, thick=.2, every=4); return drawn('35 Hudson Yards', plain(look), turn=GRID)


def yards50():
    c = 'b8b9b8'; return drawn('50 Hudson Yards', plain((33, style('yards50 base', c, '353f46', bay=6.1, floor=8.2, x=(.1, .9), y=(.12, .9), gloss=.9)), (999, style('yards50', c, '34393c', '7f8487', bay=3.05, floor=8.6, x=(.11, .89), y=(.09, .93), shine=.05, gloss=.65, vary=.3, deep=.4))), cuts=[33])


def yards15():
    glass = style('yards15', '6c7376', '4f565a', '5c6467', bay=1.5, floor=3.9, x=(.03, .97), y=(.12, .98), shine=.4, gloss=.8, vary=.25); return drawn('15 Hudson Yards', plain((40, style('yards15 base', '788185', '343d43', bay=3, floor=5, x=(.08, .92), y=(.1, .95), gloss=.8)), (999, glass)), cuts=[40])


def manhattan_west():
    return drawn('One Manhattan West', plain(style('mw1', '4d5860', '37444f', '3f4b54', bay=1.52, floor=4.2, x=(.03, .97), y=(.13, 1), shine=.5, gloss=.9, vary=.15)))


def vessel():
    b = Building('Vessel', *place(40.7538, -74.0022), 0); copper, stone = style('vessel', '63422e', kind='solid', shine=.4, night=.3), style('vessel steps', '766b62', kind='solid'); n, levels = 5, 8; cx, cy = 3.6, 1.3; r = lambda z: 8.2 + 15.4 * (z / 46) ** .9
    for ring, inner in ((0, 0.), (1, -3.4)):   # a honeycomb of stairs: landings at the knots, steps between them
        for k in range(levels):
            z0, z1 = 46 * k / levels, 46 * (k + 1) / levels
            for j in range(2 * n):
                a = (j + (k % 2) * .5) * np.pi / n
                for s in (-.5, .5):
                    c = a + s * np.pi / n; p, q = (cx + (r(z0) + inner) * np.cos(a), cy + (r(z0) + inner) * np.sin(a), z0), (cx + (r(z1) + inner) * np.cos(c), cy + (r(z1) + inner) * np.sin(c), z1); b.beam(p, q, (1.9, 1.5), copper)
                w = np.pi / n * .26; z = z1; c = a + .5 * np.pi / n; o, i = r(z) + inner + 1.2, r(z) + inner - 1.4; b.prism([(cx + o * np.cos(c - w), cy + o * np.sin(c - w)), (cx + o * np.cos(c + w), cy + o * np.sin(c + w)), (cx + i * np.cos(c + w), cy + i * np.sin(c + w)), (cx + i * np.cos(c - w), cy + i * np.sin(c - w))], z - .8, z + .5, copper, stone, floor=copper)
    return b


def spiral():
    b = Building('The Spiral (66 Hudson Boulevard)', *place(40.7552, -73.9997), GRID); glass = style('spiral', '3e4142', '2b2f30', '363a3b', bay=1.52, floor=4.1, x=(.04, .96), y=(.16, .98), shine=.25, gloss=.6, vary=.25); plants = style('spiral terraces', '6c7065', kind='solid'); c = np.array([-4183.9, 2802.6]) - (b.x, b.y); u, v = b.R @ c
    b.box(u, v, 93.4, 53.8, 0, 32, glass, plants); full, cut = (91., 51.), 6.2; floors = np.arange(32, 312, 8.)   # the terraces climb once around the tower, one at every floor; how they are spaced is read from pictures
    W, D = full; sides = [((W / 2, D / 2), (-W / 2, D / 2)), ((-W / 2, D / 2), (-W / 2, -D / 2)), ((-W / 2, -D / 2), (W / 2, -D / 2)), ((W / 2, -D / 2), (W / 2, D / 2))]; span = np.cumsum([0, 1, .7, 1, .7]) / 3.4
    for z in floors:
        t = (z - 32) / (312 - 32); step = [float(np.clip((t - span[i]) / (span[i + 1] - span[i]), 0, 1)) for i in range(4)]; p = []
        for i, (a, e) in enumerate(sides):   # what the ribbon has passed stands back, what lies ahead stands out
            a, e = np.array(a), np.array(e); d = (e - a) / np.linalg.norm(e - a); inward = np.array([-d[1], d[0]]); prev, nxt = cut if step[i - 1] >= 1 and i else 0, cut if step[(i + 1) % 4] > 0 and i < 3 else 0; m = a + (e - a) * step[i]
            if step[i] <= 0: p += [a + d * prev, e]
            elif step[i] >= 1: p += [a + d * prev + inward * cut, e + inward * cut - d * nxt * 0]
            else: p += [a + d * prev + inward * cut, m + inward * cut, m, e]
        q = np.array(p) + (u, v); import shapely
        g = shapely.Polygon(q).buffer(0); g = max(shapely.get_parts(g), key=lambda s: s.area) if g.geom_type != 'Polygon' else g; b.prism(np.array(g.exterior.coords)[:-1], z, z + 8, glass, plants)
    x, y = u, v; b.box(x, y, 62, 28, 312, 314, glass); return b


def via():
    b = Building('VIA 57 West', *place(40.7712, -73.9929), GRID); face = style('via', 'a8abad', '3b4349', bay=2.4, floor=3.05, x=(.12, .88), y=(.2, .82), shine=.3, gloss=.8, vary=.4); slope = style('via slope', 'a1a4a6', '31393e', bay=5.4, floor=6.2, x=(.18, .82), y=(.2, .8), shine=.35, gloss=.6, vary=.3, deep=1.5); court = style('via court', '938271', '353e44', bay=3, floor=3.05, x=(.2, .8), y=(.15, .85), gloss=.8, vary=.4)
    x0, x1, y0, y1 = -97., 52.5, -9.6, 49.5; cx0, cx1, cy0, cy1 = -78., 31.8, 10.5, 28.5; top = lambda x: 20 + .93 * (x + 85) if x > -85 else 12.; h = lambda x, y: 10 + (max(top(x), 10) - 10) * (y - y0) / (y1 - y0)   # a warped sheet over a court, both read from the scan of 2017
    P = lambda x, y: (x, y, h(x, y)); xs = np.r_[np.linspace(x0, cx0, 4), np.linspace(cx0, cx1, 13)[1:], np.linspace(cx1, x1, 4)[1:]]; ys = np.r_[np.linspace(y0, cy0, 4), np.linspace(cy0, cy1, 4)[1:], np.linspace(cy1, y1, 4)[1:]]
    for u, v in zip(xs, xs[1:]):
        for s, t in zip(ys, ys[1:]):
            if cx0 - .1 < u and v < cx1 + .1 and cy0 - .1 < s and t < cy1 + .1: continue
            b.face([P(u, s), P(v, s), P(v, t)], slope); b.face([P(u, s), P(v, t), P(u, t)], slope)
    for x, s in ((x0, -1), (x1, 1)): b.face([(x, y0, 0), (x, y1, 0), P(x, y1), P(x, y0)], face)
    b.face([(x0, y0, 0), (x1, y0, 0), P(x1, y0), P(x0, y0)], face); b.face([(x0, y1, 0), (x1, y1, 0)] + [P(x, y1) for x in xs[::-1]], face); c = [(cx0, cy0), (cx1, cy0), (cx1, cy1), (cx0, cy1)]
    for p, q in zip(c, c[1:] + c[:1]): b.face([(*p, 4), (*q, 4), P(*q), P(*p)], court)
    b.flat(c, 4, None); return b


def iac():
    white = style('iac', 'b3b7b8', '4e575b', 'babdbd', bay=1.6, floor=4.4, x=(.02, .98), y=(.3, .72), shine=.2, gloss=.8, vary=.25, night=.1); b = modelled('IAC Building', 1012280, plain(white)); out = []
    low, high = [np.concatenate([p for _, p in b.faces if abs(np.ptp(p[:, 2])) < .3 and abs(p[:, 2].mean() - z) < 1]) if any(np.ptp(p[:, 2]) < .3 and abs(p[:, 2].mean() - z) < 1 for _, p in b.faces) else None for z in (23.8, 47.4)]
    for s, p in b.faces:   # Gehry's sails lean back as they rise
        m = np.array([0., 0.]); f = 1 - .05 * np.clip((p[:, 2] - 24) / 24, 0, 1) if p[:, 2].max() > 26 else 1.04 - .04 * p[:, 2] / 24; out.append((s, np.c_[(p[:, :2] - m) * np.reshape(f * np.ones(len(p)), (-1, 1)) + m, p[:, 2]]))
    b.faces = out; return b


def buildings(): return [f() for f in (yards10, yards30, yards35, yards50, yards15, manhattan_west, vessel, spiral, via, iac)]
