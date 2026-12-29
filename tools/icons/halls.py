"""Stations, arenas, a church, two museums and the Statue of Liberty."""
import numpy as np

from kit import Building, circle, drawn, modelled, place, plain, rect, style

GRID = -29.24


def arch(b, x, y, z, w, h, look, axis=(1, 0), n=9):
    """A round-topped window standing on a wall: middle of its foot, width, height."""
    a = np.linspace(0, np.pi, n); r = w / 2; o = np.array(axis); pts = [(-r, z), (r, z)] + [(r * np.cos(t), z + h - r + r * np.sin(t)) for t in a]; b.face([(x + o[0] * u, y + o[1] * u, v) for u, v in pts], look)


def ball(b, x, y, z, r, look, ry=None, rz=None, n=12, rows=6):
    t = np.linspace(-np.pi / 2 + .12, np.pi / 2 - .12, rows + 1); b.loft([(z + (rz or r) * np.sin(q), circle(x, y, r * np.cos(q), n, ry=(ry or r) * np.cos(q))) for q in t], look, look)


def grand_central():
    c = 'b1a998'; wall = style('grand central', c, '31383e', bay=4.4, floor=7.2, x=(.33, .67), y=(.18, .74), gloss=.4, deep=.4); roof = style('grand central roof', '6b8175', kind='solid', night=.1); glass = style('grand central glass', '817a6a', '303a42', bay=1.6, floor=2.2, x=(.08, .92), y=(.06, .94), gloss=.7, night=.55); stone, gold, iron = style('grand central stone', 'b9b2a2', kind='solid'), style('grand central clock', 'a6987c', kind='solid', shine=.3, night=.9), style('grand central canopy', '4f5552', kind='solid')
    b = modelled('Grand Central Terminal', 1035381, plain(wall, slope=roof)); y = -43.75
    for x in (-18.5, 0, 18.5): arch(b, x, y, 8, 11.4, 21.5, glass)   # three great windows on 42nd Street
    for x in (-27.2, -9.25, 9.25, 27.2):
        for s in (-1.35, 1.35): b.prism(circle(x + s, y - 1.1, .95, 8), 7, 29.2, stone, stone)
        b.box(x, y - .7, 6, 2.6, 29.2, 31, stone, stone); b.box(x, y - .7, 6.4, 3, 5, 7, stone, stone)
    b.box(0, y - .4, 88, 1.8, 31, 34, stone, stone); b.box(0, y - 3.6, 86, 6, 5, 5.9, stone, stone); b.box(0, y - 1.5, 80, .6, .4, 4.6, iron, iron)
    b.box(0, -42, 21, 4, 36, 40.5, stone, stone); b.prism([(-9, -44), (9, -44), (9, -41), (-9, -41)], 40, 41, stone, stone); dial = lambda r, k, look: b.face([(r * np.cos(t), -44.15 - k, 41.2 + r * np.sin(t)) for t in np.arange(20) / 20 * 2 * np.pi], look); dial(2.6, 0, stone); dial(2.0, .1, gold)
    b.loft([(41, rect(0, -42.4, 13, 3)), (44, rect(0, -42.4, 8.5, 2.6)), (47, rect(0, -42.4, 3.4, 2)), (51, rect(0, -42.4, 1.2, 1.2))], stone, stone)   # Mercury, with Hercules and Minerva at his feet
    for s in (-1, 1): b.beam((0, -42.4, 48.4), (s * 3, -42.8, 50), .7, stone); ball(b, s * 5, -42.8, 44.4, 1.1, stone, n=8, rows=4)
    ball(b, 0, -42.4, 51.8, .75, stone, n=8, rows=4); return b


def guggenheim():
    b = Building('Guggenheim Museum', *place(40.78300, -73.95898), GRID); white, dark, lime, glass = style('guggenheim', 'cdc8be', kind='solid', night=.4), style('guggenheim gap', '454b4f', kind='solid', shine=.3, night=.5), style('guggenheim annex', 'b5ae9f', '535656', bay=2.7, floor=4.4, x=(.06, .94), y=(.06, .94), gloss=.25, vary=.15), style('guggenheim dome', 'afb4b5', '4c565a', kind='net', bay=2, every=2, thick=.15, shine=.3, gloss=.8, night=.6)
    def drum(x, y, rows, n=40, ry=None):   # each band leans out over the one below, with a dark slit between
        for low, high, r0, r1 in rows: b.loft([(low, circle(x, y, r0, n)), (high, circle(x, y, r1, n))], white, white); b.flat(circle(x, y, r0, n), low, white)
        for (_, low, _, r), (high, _, q, _) in zip(rows, rows[1:]): b.prism(circle(x, y, min(r, q) - 1., n), low - .1, high + .1, dark, False)
    drum(6, -8.7, [(7.4, 11.3, 15.6, 16.2), (12.4, 15.6, 16.3, 16.9), (16.7, 19.9, 17.1, 17.7), (21, 25.6, 18.1, 19.)]); b.prism(circle(6, -8.7, 14, 40), 0, 7.5, dark, False); b.loft([(25.6, circle(6, -8.7, 10.5, 12)), (28.4, circle(6, -8.7, 4, 12))], glass, glass)
    b.prism([(-14, -27), (24, -27), (24, 8), (10, 8), (10, 34.5), (-10.5, 34.5), (-14, 30)], 3.9, 7.4, white, white, floor=white); b.prism([(-8, -24), (22, -24), (22, 6), (9, 6), (9, 33), (-7, 33)], 0, 4, dark, False)   # the long level band on Fifth Avenue
    drum(-1, 22, [(7.4, 9.8, 8.4, 8.4), (11, 15, 8.6, 8.8)], 24); b.prism(circle(-1, 22, 6, 8), 15, 16.6, glass, glass); b.box(16, 20, 12, 30.5, 0, 41, lime); b.box(20, -20, 10, 12, 7.4, 14, white, white); return b


def garden():
    b = Building('Madison Square Garden', *place(40.7505, -73.9934), GRID); wall = style('msg', '9b8f7f', '564d42', bay=4.3, floor=40, x=(.46, .54), y=(0, 1), gloss=0, vary=0, deep=.3); band = style('msg glass', '605950', '2e373e', bay=4.3, floor=4.4, x=(.05, .95), y=(.1, .9), gloss=.7, night=.4); rim = style('msg rim', 'a89f8f', kind='solid'); x, y = -5.4, -.6; c = lambda r: circle(x, y, r, 96)
    b.prism(c(63), 0, 9.5, band, False); b.prism(c(65.5), 9.5, 36, wall, False, floor=rim); b.prism(c(63.5), 36, 40, band, False); b.prism(c(66), 40, 44, rim, False, floor=rim); b.flat(c(65.5), 36, rim)
    # The roof: a raised rim, a gutter with the machines in it (tops.json), a flat disc and a sunken hub. Heights of gutter, disc and hub: the city's 3-D model; of the rim: the laser scan of 2017; how wide the rim is: by eye.
    white = style('msg roof rim', 'b9b5aa', kind='solid'); r = lambda q, n=48: circle(x, y, q, n)
    b.prism(c(66), 44, 46.5, rim, False); b.flat(c(66), 46.5, white, holes=[r(61.9)]); b.prism(r(61.9), 42.5, 46.5, white, False); b.flat(r(61.9), 42.5, None, holes=[r(48.4)]); b.prism(r(48.4), 42.5, 45.3, white, False); b.flat(r(48.4), 45.3, None, holes=[r(9, 12)]); b.prism(r(9, 12), 41.4, 45.3, white, False); b.flat(r(9, 12), 41.4); b.prism(r(6.8, 12), 41.4, 44.3, white)
    low = modelled('', 1082908, lambda z, n, c, lo, hi, a: False if hi > 31 else None if abs(n[2]) > .6 else band); m = b.R @ (low.x - b.x, low.y - b.y)   # the halls and stairs around it
    for s, p in low.faces:
        q = np.c_[p[:, :2] @ b.R.T + m, p[:, 2]]; lo, hi = q[:, 2].min(), q[:, 2].max()
        if np.hypot(*(q[:, :2].mean(0) - (x, y))) <= 60: continue
        if not s or q[:, 0].mean() > 50 or hi < 6: b.face(q, 'msg glass' if s else None); continue   # towards Seventh Avenue it is a glazed bridge
        b.face(np.c_[q[:, :2], np.maximum(q[:, 2], 5.4)], wall)   # concrete panels on a dark foot, as in site/js/famous-brooklyn.js
        if lo < 5: b.face(np.c_[q[:, :2], np.minimum(q[:, 2], 5.4)], 'msg glass')
    # The escalator towers at the four corners with their screens, sized as in famous-brooklyn.js.
    metal, screen = style('msg metal', '7f7f7c', kind='solid'), style('msg screen', '1f5fa8', kind='solid', night=1.6)
    for a in np.radians([45, 135, 225, 315]):
        at = lambda r, t: (x + np.cos(a) * r - np.sin(a) * t, y + np.sin(a) * r + np.cos(a) * t); o = [at(60, -8.5), at(72.5, -8.5), at(72.5, 8.5), at(60, 8.5)]; b.prism(o, 5, 33.2, wall, metal); b.prism(o, 0, 5, band, False); u, v = at(72.58, -6.7), at(72.58, 6.7); b.wall(u, v, 9.2, 22.6, screen)
    return b


def barclays():
    import shapely
    rust = style('barclays', '62483f', '462d24', kind='bands', bay=2.2, floor=2.6, x=(.05, .95), y=(.35, .85), gloss=.15, vary=.8, deep=.2, night=.1); glass = style('barclays glass', '5a473f', '31393e', bay=3, floor=9, x=(.05, .95), y=(.04, .96), gloss=.8, night=.6); steel = style('barclays steel', '5a433b', kind='solid', shine=.05, night=.15)
    b = modelled('Barclays Center', 3398156, lambda z, n, c, lo, hi, a: False if lo > 21 or hi > 26 and abs(n[2]) > .1 else None if abs(n[2]) > .75 else glass if hi < 10 else rust, turn=0); upper = modelled('', 3398156, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .75 and lo > 25 else False, turn=0)
    high = shapely.simplify(shapely.union_all([shapely.buffer(shapely.Polygon(p[:, :2]), .4) for _, p in upper.faces]), .7); high = max(shapely.get_parts(high), key=lambda q: q.area); o = np.array(high.exterior.coords)[:-1]; h = lambda x, y: 45 - 18 * ((x - 12) / 65) ** 2 - 3 * (y / 60) ** 2   # the roof is one low dome, as in the city's model
    o = np.concatenate([a + (e - a) * np.arange(k := max(1, int(np.hypot(*(e - a)) / 9)))[:, None] / k for a, e in zip(o, np.roll(o, -1, 0))]); m = np.array([12., 2.]); ring = lambda f: [(*p, h(*p)) for p in m + (o - m) * f]
    for f, g in zip((1, .8, .55, .28), (.8, .55, .28, 0)):
        p, q = ring(f), ring(g)
        for i in range(len(o)): j = (i + 1) % len(o); b.face([p[i], p[j], q[j]], None); b.face([p[i], q[j], q[i]], None) if g else None
    p = ring(1)
    for i in range(len(o)): j = (i + 1) % len(o); b.face([(*o[i], 0), (*o[j], 0), (o[j][0], o[j][1], p[j][2] + .8), (o[i][0], o[i][1], p[i][2] + .8)], rust)
    tip = np.array([(-101.6, 52), (-97, 67), (-89.5, 76), (-71, 86), (-47, 83), (-43, 80), (-53, 64), (-63, 53), (-74, 41), (-89, 32), (-94, 40)]); t = np.arange(24) / 24 * 2 * np.pi; eye = np.c_[-76 + 17 * np.cos(t) * .7 - 9 * np.sin(t) * .7, 64 + 17 * np.cos(t) * .7 + 9 * np.sin(t) * .7]   # the canopy over the plaza with its open eye, from the scan of 2017
    b.prism(tip, 9.5, 14, rust, False); b.prism(eye[::-1], 9.5, 14, steel, False); b.flat(tip, 14, steel, [eye]); b.flat(tip, 9.5, steel, [eye]); return b


def st_patricks():
    c = 'bbb9b2'; wall = style('st patricks', c, '373b40', bay=5.6, floor=15, x=(.34, .66), y=(.2, .82), gloss=.3, deep=.6); spire = style('st patricks spire', c, '4e4d4a', bay=2.1, floor=6, x=(.3, .7), y=(.15, .85), gloss=.05, deep=.5); roof = style('st patricks roof', '616a65', kind='solid', night=.1); rose = style('st patricks rose', '333841', kind='solid', shine=.4, night=.7)
    return drawn("St. Patrick's Cathedral", lambda z, n, c, lo, hi, a: (spire if z > 54 else roof) if .1 < abs(n[2]) < .97 else None if abs(n[2]) > .9 else spire if z > 45 else wall)


def court_square():
    glass = style('court square', '41554f', '2f423e', '3c4e48', bay=1.52, floor=3.95, x=(.04, .96), y=(.3, .98), shine=.35, gloss=.9, vary=.25); return modelled('One Court Square', 4307108, plain(glass), turn=0)


def brooklyn_tower():
    dark = style('brooklyn tower', '332b26', '31393f', '27221f', bay=1.9, floor=3.7, x=(.24, .76), y=(.08, .96), shine=.3, gloss=.8, vary=.4, deep=.4, thick=.25, every=4); bank = style('dime bank', 'b5b0a6', '34393d', bay=6, floor=13, x=(.3, .7), y=(.15, .8), deep=.6); return drawn('The Brooklyn Tower', plain((20, bank), (999, dark)), cuts=[20])


def liberty():
    fort, terrace, stone = style('liberty fort', '726b5f', kind='solid'), style('liberty terrace', '949188', kind='solid'), style('liberty pedestal', '978f81', '454037', bay=5, floor=9, x=(.3, .7), y=(.2, .75), gloss=.05, deep=.8, night=.7)
    return drawn('Statue of Liberty', lambda z, n, c, lo, hi, a: False if hi > 47.4 or lo > 46 else None if z < 14 and n[2] > .9 else terrace if abs(n[2]) > .9 and hi < 30 else fort if hi < 25 else stone, turn=32.7)   # the pedestal and the fort only: the figure stands in tools/places/rides.py


def trinity():
    """Outline and heights from the city's own shape, bays and spire as in site/js/famous-rockefeller.js, which takes over from close by."""
    b = Building('Trinity Church', -5246.28, -2443.3, turn=-31.77); brown = '685950'; wall = style('trinity', brown, '2b2621', '5d4f47', bay=4.1, floor=12.6, x=(.33, .67), y=(.34, .88), gloss=.1, deep=.6); belfry = style('trinity tower', brown, '2b2621', '5d4f47', bay=4.4, floor=14.6, x=(.32, .68), y=(.2, .85), gloss=.1, deep=.6)
    stone, lead, seamed = style('trinity spire', '6c5e54', kind='solid', night=.1), style('trinity lead', '707376', kind='solid', night=.1), style('trinity roof', '685d53', kind='solid', night=.1)

    def house(x0, x1, y0, y1, eaves, top, roof, along=True):   # walls with a steep roof, its ridge along x or along y
        b.prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, eaves, wall, False); x, y = (x0 + x1) / 2, (y0 + y1) / 2
        p, q = ((x0, y, top), (x1, y, top)) if along else ((x, y0, top), (x, y1, top)); c = [(x0, y0, eaves), (x1, y0, eaves), (x1, y1, eaves), (x0, y1, eaves)]
        for f in ([c[0], c[1], q, p], [c[2], c[3], p, q]) if along else ([c[1], c[2], q, p], [c[3], c[0], p, q]): b.face(f, roof)
        for f in ([c[1], c[2], q], [c[3], c[0], p]) if along else ([c[0], c[1], p], [c[2], c[3], q]): b.face(f, stone)
    house(-28.1, 17.4, -6, 6, 24.8, 28.4, seamed); house(-34.4, -16.6, 11.9, 18.45, 11.2, 14.8, lead); house(-35.9, -13, -25.6, -16.1, 9.4, 13, lead)
    for s in (-1, 1):
        o = [(-28.1, 6 * s), (16.45, 6 * s), (16.45, 11.9 * s), (-28.1, 11.9 * s)]; b.prism(o, 0, 13.4, wall, False); q = [(*o[3], 13.4), (*o[2], 13.4), (*o[1], 16.4), (*o[0], 16.4)]; b.face(q if s < 0 else q[::-1], lead)
        for (x, _), d in zip(o[:2], (1, -1)): t = [(x, 6 * s, 13.4), (x, 11.9 * s, 13.4), (x, 6 * s, 16.4)]; b.face(t[::d * s], stone)
        house(11.15, 16.4, *sorted((11.9 * s, 16.4 * s)), 6.6, 10, lead, False)
    b.prism([(-34.4, -11.9), (-28.1, -11.9), (-28.1, 11.9), (-34.4, 11.9)], 0, 10.4, wall, lead); b.prism([(-33.8, -16.1), (-16.1, -16.1), (-16.1, -11.9), (-33.8, -11.9)], 0, 9, wall, lead); b.prism([(-41.5, 5.9), (-34.4, 5.9), (-34.4, 14.5), (-39, 14.5), (-39, 17.3), (-41.5, 17.3)], 0, 8.7, wall, lead)

    x, y = 21.9, .08; b.box(x, y, 8.8, 8.8, 0, 43.8, belfry, stone); ring = lambda r, x=x, y=y, n=8: circle(x, y, r, n, 180 / n); b.loft([(43.8, ring(3.95)), (83, ring(.18)), (86, ring(.05))], stone)
    for i in (-1, 1):
        for j in (-1, 1): b.loft([(q, ring(r, x + 4.3 * i, y + 4.3 * j, 4)) for q, r in ((0, 1.25), (34, 1.05), (46, .9), (51.5, .05))], stone)
    return b


def buildings(): return [f() for f in (grand_central, guggenheim, garden, barclays, st_patricks, court_square, brooklyn_tower, liberty, trinity)]
