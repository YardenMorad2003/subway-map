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
    c = 'd6cbb3'; wall = style('grand central', c, '39424a', bay=4.4, floor=7.2, x=(.33, .67), y=(.18, .74), gloss=.4, deep=.4); roof = style('grand central roof', '7d9a8a', kind='solid', night=.1); glass = style('grand central glass', '9a917c', '3c4a54', bay=1.6, floor=2.2, x=(.08, .92), y=(.06, .94), gloss=.7, night=.55); stone, gold, iron = style('grand central stone', 'ddd3bd', kind='solid'), style('grand central clock', 'd9b866', kind='solid', shine=.3, night=.9), style('grand central canopy', '59605c', kind='solid')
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
    b = Building('Guggenheim Museum', *place(40.78300, -73.95898), GRID); white, dark, lime, glass = style('guggenheim', 'ece6d8', kind='solid', night=.4), style('guggenheim gap', '4d5358', kind='solid', shine=.3, night=.5), style('guggenheim annex', 'd9d0bb', '9fa5a4', bay=2.7, floor=4.4, x=(.06, .94), y=(.06, .94), gloss=.25, vary=.15), style('guggenheim dome', 'cfd6d8', '8fa3ac', kind='net', bay=2, every=2, thick=.15, shine=.3, gloss=.8, night=.6)
    def drum(x, y, rows, n=40, ry=None):   # each band leans out over the one below, with a dark slit between
        for low, high, r0, r1 in rows: b.loft([(low, circle(x, y, r0, n)), (high, circle(x, y, r1, n))], white, white); b.flat(circle(x, y, r0, n), low, white)
        for (_, low, _, r), (high, _, q, _) in zip(rows, rows[1:]): b.prism(circle(x, y, min(r, q) - 1., n), low - .1, high + .1, dark, False)
    drum(6, -8.7, [(7.4, 11.3, 15.6, 16.2), (12.4, 15.6, 16.3, 16.9), (16.7, 19.9, 17.1, 17.7), (21, 25.6, 18.1, 19.)]); b.prism(circle(6, -8.7, 14, 40), 0, 7.5, dark, False); b.loft([(25.6, circle(6, -8.7, 10.5, 12)), (28.4, circle(6, -8.7, 4, 12))], glass, glass)
    b.prism([(-14, -27), (24, -27), (24, 8), (10, 8), (10, 34.5), (-10.5, 34.5), (-14, 30)], 3.9, 7.4, white, white, floor=white); b.prism([(-8, -24), (22, -24), (22, 6), (9, 6), (9, 33), (-7, 33)], 0, 4, dark, False)   # the long level band on Fifth Avenue
    drum(-1, 22, [(7.4, 9.8, 8.4, 8.4), (11, 15, 8.6, 8.8)], 24); b.prism(circle(-1, 22, 6, 8), 15, 16.6, glass, glass); b.box(16, 20, 12, 30.5, 0, 41, lime); b.box(20, -20, 10, 12, 7.4, 14, white, white); return b


def garden():
    b = Building('Madison Square Garden', *place(40.7505, -73.9934), GRID); wall = style('msg', 'bfae95', 'a18f77', bay=4.3, floor=40, x=(.46, .54), y=(0, 1), gloss=0, vary=0, deep=.3); band = style('msg glass', '6d645a', '2f3a42', bay=4.3, floor=4.4, x=(.05, .95), y=(.1, .9), gloss=.7, night=.4); rim = style('msg rim', 'cfc2ab', kind='solid'); x, y = -5.4, -.6; c = lambda r: circle(x, y, r, 96)
    b.prism(c(63), 0, 9.5, band, False); b.prism(c(65.5), 9.5, 36, wall, False, floor=rim); b.prism(c(63.5), 36, 40, band, False); b.prism(c(66), 40, 44, rim, False, floor=rim); b.flat(c(66), 44); b.flat(c(65.5), 36, rim)
    low = modelled('', 1082908, lambda z, n, c, lo, hi, a: False if hi > 31 else None if abs(n[2]) > .6 else band); m = b.R @ (low.x - b.x, low.y - b.y)   # the halls and stairs around it
    for s, p in low.faces: q = np.c_[p[:, :2] @ b.R.T + m, p[:, 2]]; b.face(q, 'msg glass' if s else None) if np.hypot(*(q[:, :2].mean(0) - (x, y))) > 60 else None
    return b


def barclays():
    import shapely
    rust = style('barclays', '7a4a35', '4c2f24', kind='bands', bay=2.2, floor=2.6, x=(.05, .95), y=(.35, .85), gloss=.15, vary=.8, deep=.2, night=.1); glass = style('barclays glass', '6d4a3a', '39444b', bay=3, floor=9, x=(.05, .95), y=(.04, .96), gloss=.8, night=.6); steel = style('barclays steel', '6f4431', kind='solid', shine=.05, night=.15)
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
    c = 'dcd9d0'; wall = style('st patricks', c, '4a5058', bay=5.6, floor=15, x=(.34, .66), y=(.2, .82), gloss=.3, deep=.6); spire = style('st patricks spire', c, '8d8b85', bay=2.1, floor=6, x=(.3, .7), y=(.15, .85), gloss=.05, deep=.5); roof = style('st patricks roof', '6f7a74', kind='solid', night=.1); rose = style('st patricks rose', '3d4550', kind='solid', shine=.4, night=.7)
    return drawn("St. Patrick's Cathedral", lambda z, n, c, lo, hi, a: (spire if z > 54 else roof) if .1 < abs(n[2]) < .97 else None if abs(n[2]) > .9 else spire if z > 45 else wall)


def court_square():
    glass = style('court square', '86a79b', '5d8a80', '7a9c90', bay=1.52, floor=3.95, x=(.04, .96), y=(.3, .98), shine=.35, gloss=.9, vary=.25); return modelled('One Court Square', 4307108, plain(glass), turn=0)


def brooklyn_tower():
    dark = style('brooklyn tower', '3a2e26', '3b464d', '2b2420', bay=1.9, floor=3.7, x=(.24, .76), y=(.08, .96), shine=.3, gloss=.8, vary=.4, deep=.4, thick=.25, every=4); bank = style('dime bank', 'd8d2c4', '40474c', bay=6, floor=13, x=(.3, .7), y=(.15, .8), deep=.6); return drawn('The Brooklyn Tower', plain((20, bank), (999, dark)), cuts=[20])


def liberty():
    fort, stone = style('liberty fort', '9d9484', kind='solid'), style('liberty pedestal', 'b9ab92', '6d6455', bay=5, floor=9, x=(.3, .7), y=(.2, .75), gloss=.05, deep=.8, night=.7); skin, robe, gold = style('liberty', '86ab99', kind='solid', shine=.03, night=.22), style('liberty robe', '8bb09e', '6c9181', '86ab99', bay=.95, floor=60, x=(.3, .62), y=(0, 1), gloss=0, vary=0, deep=.25, night=.22), style('liberty flame', 'f3c04a', kind='solid', shine=.4, night=1.)
    b = drawn('Statue of Liberty', lambda z, n, c, lo, hi, a: False if hi > 47.4 or lo > 46 else None if z < 14 and n[2] > .9 else fort if hi < 25 else stone, turn=32.7); x, y = b.R @ (4.1, -.65); e = lambda z, r, ry, dx=0, dy=0: (z, circle(x + dx, y + dy, r, 18, ry=ry))   # she looks south-east, to the harbour's mouth; the figure is modelled by hand at its true height
    b.loft([e(47, 5.6, 5.), e(48.5, 5.2, 4.6), e(56, 4.7, 4.1), e(62, 4.3, 3.7), e(66, 4.5, 3.6), e(70, 4.4, 3.2), e(72.6, 3.5, 2.5), e(74, 1.7, 1.6)], robe, skin); b.loft([e(74, 1.3, 1.3), e(75.6, 1.2, 1.3)], skin); ball(b, x, y - .1, 77.8, 1.75, skin, ry=1.95, rz=2.5)
    b.loft([e(78.6, 2.05, 2.2), e(80, 2.3, 2.45)], skin, skin)
    for k in range(7): t = np.radians(-90 + (k - 3) * 25); u = np.array([np.cos(t), np.sin(t)]); b.beam((x + 2 * u[0], y + 2 * u[1], 79.8), (x + 4.6 * u[0], y + 4.6 * u[1], 82.2 + .8 * np.cos((k - 3) * .4)), (.42, .3), skin)
    arm = lambda z, r, dx, dy: (z, circle(x + dx, y + dy, r, 10)); b.loft([arm(69, 1.9, -3.2, -.2), arm(73, 1.75, -4., -.5), arm(78, 1.35, -4.7, -.9), arm(84, .95, -5., -1.1), arm(86.5, .8, -5., -1.1)], robe, skin); b.loft([arm(85.5, .45, -5, -1.1), arm(88.2, .8, -5, -1.1), arm(88.3, 1.75, -5, -1.1), arm(89, 1.75, -5, -1.1), arm(89.1, .8, -5, -1.1)], skin, skin); b.loft([arm(89, .8, -5, -1.1), arm(90.3, 1.25, -5, -1.1), arm(91.6, .85, -5.1, -1.1), arm(93, .1, -5.2, -1.1)], gold)
    b.beam((x + 4, y - .2, 70.5), (x + 4.7, y - 1.6, 65.2), 2.2, robe); b.beam((x + 4.7, y - 1.6, 65.4), (x + 3.4, y - 4., 66), 1.6, skin)
    t = np.array([(x + 2.9, y - 4.5), (x + 6.6, y - 2.7), (x + 6.3, y - 2.1), (x + 2.6, y - 3.9)]); b.loft([(64.6, t), (71.6, t - (0, -.7))], skin, skin); return b


def buildings(): return [f() for f in (grand_central, guggenheim, garden, barclays, st_patricks, court_square, brooklyn_tower, liberty)]
