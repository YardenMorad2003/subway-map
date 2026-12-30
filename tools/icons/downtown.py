"""Lower Manhattan: the World Trade Center, Brookfield Place, Gehry's rippling tower, the stacked boxes of Leonard Street."""
import numpy as np
import shapely

from kit import Building, circle, drawn, modelled, place, plain, rect, style


def one_wtc():
    b = Building('One World Trade Center', -5335.6, -1887.2); glass = style('wtc1', '4c585f', '45535d', '46535b', bay=1.52, floor=4.05, x=(.03, .97), y=(.12, 1), shine=.8, gloss=1, vary=.18); base = style('wtc1 base', '5e6466', '4e585d', bay=1.2, floor=19, x=(.2, .8), y=(.02, .98), shine=.4, gloss=.8, vary=.3, night=.15); edge = style('wtc1 edge', '747779', kind='solid', shine=.5); mast = style('wtc1 mast', 'b9bcbd', kind='solid', shine=.3, night=.5); ring = style('wtc1 ring', 'a1a5a7', kind='solid', shine=.2)
    c = lambda r, start: np.array([(r * np.cos(np.radians(start + 90 * k)), r * np.sin(np.radians(start + 90 * k))) for k in range(4)]); low, high = c(44.2, 18), c(31.1, 63); b.prism(low, 0, 57, base, False)
    # the foot: no shops (b.foot), a blind base of glass fins 57 m high, and in the middle of each side a wall of clear glass 15 m high over the doors, with a flat steel canopy. Sizes of these by eye
    b.foot = False; lobby = style('wtc1 lobby', '6f7578', '2a3136', '8a8f92', bay=1.56, floor=5.2, x=(.03, .97), y=(.0, .975), shine=.6, gloss=1, vary=.08, night=.7)
    for i in range(4):
        p, q = low[i], low[(i + 1) % 4]; t = (q - p) / np.hypot(*(q - p)); n = np.array([t[1], -t[0]]); m, w = (p + q) / 2, 13.5
        b.prism([m - t * w, m - t * w + n * .3, m + t * w + n * .3, m + t * w], 0, 15.6, lobby, edge); b.prism([m - t * (w - 2), m - t * (w - 2) + n * 3.2, m + t * (w - 2) + n * 3.2, m + t * (w - 2)], 4.7, 4.95, edge, edge)
    for i in range(4):   # square at the foot, a square turned by 45 degrees at the top, eight tall triangles between
        j = (i + 1) % 4; b.face([(*low[i], 57), (*low[j], 57), (*high[i], 413)], glass); b.face([(*low[j], 57), (*high[j], 413), (*high[i], 413)], glass)
        for p, q in ((low[i], high[i]), (low[j], high[i])): b.beam((*p, 57), (*q, 413), .7, edge)
    # the roof as the laser scan of 2017 has it: open to a floor 10 m down, four blocks of cooling fans (crowns.txt), over them a steel ring in three steps, four piers with cables to the mast
    q = lambda p: np.asarray(p, float) @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); t = np.radians(18.1); deep = style('wtc1 pit', '55585a', kind='solid'); hole = circle(0, 0, 16, 24)
    b.prism(high, 413, 417, edge, False); b.flat(high, 417, None, [hole]); b.flat(hole, 406.6)
    for u, v in zip(hole, np.roll(hole, -1, 0)): b.wall(v, u, 406.6, 417, deep)
    for (x0, y0), (x1, y1) in (((4.1, 10.8), (11.2, 4.1)), ((-1.7, 11.6), (-9.1, 4.1)), ((-1.7, -9.9), (-10.3, -2.5)), ((3.7, -9.9), (10.3, -1.2))):
        m, n = np.sign(x1) * 17, np.sign(y0) * 17; g = shapely.Polygon([(x0, y0), (x1, y1), (m, y1), (m, n), (x0, n)]).intersection(shapely.Polygon(circle(0, 0, 15.9, 24))); b.prism(q(np.array(g.exterior.coords)[:-1]), 406.6, 415.8, deep)
    for r, s, z in ((16, 16.5, 426.6), (18.9, 19.4, 426.6), (19.2, 20.5, 423.3), (20.3, 21.7, 419.9)):
        i, o = circle(0, 0, r, 32), circle(0, 0, s, 32)
        for k in range(32): m = (k + 1) % 32; b.flat([i[k], o[k], o[m], i[m]], z, ring); b.wall(o[k], o[m], z - .7, z, ring); b.wall(i[m], i[k], z - .7, z, ring)
    for u in circle(0, 0, 1, 64): v = np.array([-u[1], u[0]]) * .2; b.flat([u * 16.4 - v, u * 19 - v, u * 19 + v, u * 16.4 + v], 426.5, ring)
    for p, i, o in zip(circle(0, 0, 1, 24), circle(0, 0, 17.4, 24), circle(0, 0, 21, 24)): b.beam((*o, 417), (*i, 426), .3, ring, up=(*p, 0))
    for k in range(4):
        u = circle(0, 0, 1, 4, 18.1)[k]; v = np.array([-u[1], u[0]]); b.prism([u * 10.8 - v * 2.4, u * 16.6 - v * 2.4, u * 16.6 + v * 2.4, u * 10.8 + v * 2.4], 426, 427, ring, ring)
        for w in (-2, 2): b.beam((*(u * 11.2 + v * w), 406.6), (*(u * 11.2 + v * w), 426), .5, mast)
        b.beam((*(u * 11.5), 427), (*(u * 2), 457), .3, mast)
    b.loft([(z, circle(0, 0, r, 10)) for r, z in ((2.6, 406.6), (2.2, 456.4), (3.2, 456.5), (3.2, 458.8), (2.3, 458.9), (2.2, 483), (1.9, 484), (1.9, 495), (1.4, 496), (1.3, 520), (.8, 521), (.6, 538), (.1, 541.3))], mast); return b


def three_wtc():
    glass = style('wtc3', '4e575c', '404d55', '465156', bay=1.5, floor=4.1, x=(.04, .96), y=(.14, .98), shine=.5, gloss=1, vary=.25); brace = style('wtc3 braces', 'a8adaf', kind='solid', shine=.35); b = blind(drawn('3 World Trade Center', plain(glass), turn=-25.6))
    q = np.concatenate([p for _, p in b.faces if p[:, 2].max() > 300]); q = np.c_[q[:, :2] @ b.R.T, q[:, 2]]; x0, x1, y0, y1 = q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()
    for x, y, u, v in ((x0, None, y0, y1), (x1, None, y0, y1)):   # steel braces stand out on the two short sides
        out = .5 * np.sign(x - (x0 + x1) / 2)
        for k in range(8): z = 76 + k * 34; s = 1 if k % 2 else -1; m, h = (u + v) / 2, (v - u) / 2 * .8; b.beam((x + out, m - s * h, z), (x + out, m + s * h, z + 34), .9, brace, up=(1, 0, 0))
    return b


def blind(b): b.foot = False; return b   # no shops with awnings in its foot: the tower's own glass runs down to the sidewalk


def four_wtc(): return blind(drawn('4 World Trade Center', plain(style('wtc4', '545d62', '49565d', '4e595e', bay=1.52, floor=4.1, x=(.03, .97), y=(.05, 1), shine=.8, gloss=1, vary=.12)), turn=29))
def seven_wtc(): return blind(drawn('7 World Trade Center', plain((22, style('wtc7 base', '5c5f60', '4c5153', bay=.6, floor=22, x=(.3, .7), y=(.02, .98), shine=.5, gloss=.6, night=.2)), (999, style('wtc7', '525b60', '45535a', '4e585d', bay=1.52, floor=4.1, x=(.03, .97), y=(.16, 1), shine=.7, gloss=1, vary=.2))), cuts=[22]))


def oculus():
    b = Building('Oculus', *place(40.7115, -74.0113), -39.8); white, skin, light = style('oculus', 'd3d4d3', kind='solid', shine=.3, night=.35), style('oculus skin', 'a7adaf', '465055', bay=2, floor=60, x=(.2, .8), y=(0, 1), shine=.2, gloss=.7, night=.3), style('oculus glass', '4e585d', kind='solid', shine=.9, night=.5)
    ridge = lambda u: 20 + 16.5 * np.cos(np.clip((u + 8) / 52, -1, 1) * np.pi / 2) ** .8; rise = lambda v: .62 * v + .003 * v * v   # both read from the laser scan of 2017
    us = np.arange(-54, 38.1, 2.); half = lambda u: 17.5 * np.sqrt(max(1 - ((u + 8) / 49) ** 2, .02)); north = lambda u: np.interp(u, [-54, -40, -20, 10, 32, 38], [9, 19, 30, 47, 44, 28]); south = lambda u: np.interp(u, [-54, -50, -18, 4, 38], [27, 37, 35, 29, 9])
    for s, reach in ((1, north), (-1, south)):
        for u in us:
            w, z = half(u), ridge(u); foot, knee, top = (u, s * w, 0), (u, s * w * .86, z * .5), (u, s * 1.8, z); r = reach(u); tip = (u, s * r, z + rise(r - 1.8)); mid = (u, s * (1.8 + r) / 2, z + rise((r - 1.8) / 2))
            for a, c, t in ((foot, knee, 1.), (knee, top, .9), (top, mid, .8), (mid, tip, .5)): b.beam(a, c, (.42, t * 1.5), white)
        for u, v in zip(us, us[1:]):
            q = lambda x, k: ((x, s * half(x), 0), (x, s * half(x) * .84, ridge(x) * .5 - .3), (x, s * 1.6, ridge(x) - .6))[k]
            for k in (0, 1): b.face([q(u, k), q(v, k), q(v, k + 1), q(u, k + 1)], skin)
    for u, v in zip(us, us[1:]): b.face([(u, -1.8, ridge(u)), (v, -1.8, ridge(v)), (v, 1.8, ridge(v)), (u, 1.8, ridge(u))], light)
    return b


def spruce():
    steel = style('spruce', '7f8385', '31393e', bay=1.6, floor=3.1, x=(.22, .78), y=(.24, .82), shine=.45, gloss=.8, vary=.4); brick = style('spruce base', '86604f', '2d3134', bay=3, floor=4.5, x=(.25, .75), y=(.2, .8), deep=.3)
    b = modelled('8 Spruce Street', 1087485, lambda z, n, c, lo, hi, a: None if abs(n[2]) > .6 else brick if hi < 30 else steel if hi - lo < 9 else 'spruce'); out = []; k = [i for i, (s, p) in enumerate(b.faces) if len(p) == 4 and np.ptp(p[:, 2]) > 9 and p[:, 2].max() > 30]
    for i in k:   # the steel ripples: each wall is cut into strips that swell and fall back
        p = b.faces[i][1]; lo, hi = p[:, 2].min(), p[:, 2].max(); a, c = p[p[:, 2] < lo + .1][:2]; d = (c - a)[:2]; L = np.hypot(*d)
        if L < 4: out.append(b.faces[i]); continue
        d /= L; n = np.array([d[1], -d[0]]); m = np.mean([q[:, :2].mean(0) for _, q in b.faces], 0); n = n if n @ (a[:2] - m) > 0 else -n; cols, rows = max(2, int(round(L / 1.6))), max(1, int(round((hi - lo) / 9.3))); us, zs = np.linspace(0, L, cols + 1), np.linspace(lo, hi, rows + 1)
        def at(u, z): g = a[:2] @ d + u; w = 1.15 * (1 + np.sin(g / 2.35 + 1.5 * np.sin(z / 31 + g / 17) + n[0] * 2)) * min(1, u / 1.5, (L - u) / 1.5) * min(1, (z - 24) / 30 if z < 54 else 1); return (*(a[:2] + d * u + n * max(w, 0)), z)
        sid = b.faces[i][0]; out += [(sid, np.array([at(us[x], zs[y]), at(us[x + 1], zs[y]), at(us[x + 1], zs[y + 1]), at(us[x], zs[y + 1])])) for x in range(cols) for y in range(rows)]
    b.faces = [f for i, f in enumerate(b.faces) if i not in set(k)] + out; return b


def leonard():
    b = Building('56 Leonard Street', *place(40.71766, -74.0063), 60.8); slab = style('leonard slab', 'b1b0ac', kind='solid'); glass = style('leonard', 'a6a6a2', '3f4a52', '768187', bay=2.4, floor=3.9, x=(.05, .95), y=(.13, 1), gloss=.95, vary=.5); W, D = 24., 34.; rng = np.random.default_rng(56); z = 0   # which rooms stick out is made up; how the stack loosens towards the top is not
    while z < 250:
        loose = 0 if z < 15 else 1.6 if z < 45 else .55 if z < 185 else 3.4; n = 2 if z > 185 else 1; h = 3.9 * n; dx, dy = rng.uniform(-loose, loose, 2); w, d = W + rng.uniform(-loose, loose), D + rng.uniform(-loose, loose)
        if z > 195: w, d = W * rng.uniform(.7, 1.02), D * rng.uniform(.68, 1.02); dx, dy = rng.uniform(-1, 1) * (W - w) / 2 * 1.5, rng.uniform(-1, 1) * (D - d) / 2 * 1.5
        b.box(dx, dy, w, d, z, z + h - .45, glass, slab); b.prism(rect(dx, dy, w + (.6 if n < 2 else 1.6), d + (.6 if n < 2 else 1.6)), z + h - .45, z + h, slab, slab, floor=slab)
        if n < 2 and loose > .5 and rng.random() < .6:   # single balconies
            s = 1 if rng.random() < .5 else -1; b.box(dx + rng.uniform(-6, 6), dy + s * (d / 2 + .9), 7, 1.8, z - .3, z + .7, slab, slab)
        z += h
    return b


def chase_plaza(): return modelled('28 Liberty Street', 1001021, plain(style('liberty', '989b9b', '2c3338', '74797b', bay=1.47, floor=3.95, x=(.14, .86), y=(.28, .96), every=6, thick=.17, shine=.25, gloss=.8, vary=.5, deep=.3)))
def one_liberty(): return modelled('One Liberty Plaza', 1001068, plain(style('one liberty', '292726', '31363a', '212020', bay=7.6, floor=4.2, kind='bands', x=(.05, .95), y=(.4, .96), gloss=.7, vary=.4, deep=.6)))


def long_lines():
    c = '927c72'; wall = style('long lines', c, '58473f', bay=4.6, floor=60, x=(.42, .58), y=(0, 1), gloss=0, vary=0, deep=.5); vent = style('long lines vents', c, '39322f', bay=4.6, floor=12, x=(.12, .88), y=(.08, .92), gloss=.05, deep=2.)
    return modelled('33 Thomas Street', 1085517, plain((46, wall), (58, vent), (142, wall), (154, vent), (999, wall)), turn=-30.8, cuts=[46, 58, 142, 154])


def financial():
    c = '988a7c'; low = style('wfc low', c, '303a42', bay=2.9, floor=3.95, x=(.27, .73), y=(.28, .78), gloss=.8, deep=.2); mid = style('wfc mid', c, '334049', bay=2.9, floor=3.95, x=(.17, .83), y=(.16, .86), gloss=.9, vary=.3); high = style('wfc high', '7b7871', '39474f', bay=2.9, floor=3.95, x=(.06, .94), y=(.07, .95), shine=.2, gloss=.95, vary=.3); copper = style('wfc roof', '6b8579', kind='solid', shine=.05, night=.15); garden = style('winter garden', 'c8cdce', '525c60', bay=3, floor=3, x=(.06, .94), y=(.06, .94), shine=.3, gloss=.9, night=.4)
    def tower(name, bin_, top): return modelled(name, bin_, plain((55, low), (110, mid), (top, high), (999, copper), slope=copper), turn=17.5 if bin_ != 1000057 else 0, cuts=[55, 110, top])
    seen = []; drawn('2 World Financial Center', lambda z, n, c, lo, hi, a: seen.append(c[:2]) if z > 192 else None, turn=17); mid_ = np.mean(seen, 0); under = lambda z, c: z > 181.5 and np.hypot(c[0] - mid_[0], c[1] - mid_[1]) < 24   # the dome as volunteers drew it is crumpled into uneven facets; a smooth one of the same size takes its place (job 259, sizes from their drawing)
    two = drawn('2 World Financial Center', lambda z, n, c, lo, hi, a: False if under(z, c) else (copper if z > 179 else garden if 23 < hi < 41 and abs(n[2]) > .1 and abs(n[2]) < .98 else None if abs(n[2]) > .9 else mid) if abs(n[2]) > .3 or z > 179 else low if z < 55 else mid if z < 110 else high, turn=17, cuts=[55, 110], title='2 World Financial Center (225 Liberty)')
    two.loft([(z, circle(mid_[0], mid_[1], r, 28)) for z, r in ((179.5, 23.), (184., 22.8), (187., 21.6), (190., 19.6), (193., 16.6), (195.5, 13.2), (197.5, 9.4), (199., 5.2), (199.65, .3))], copper)
    return [tower('1 World Financial Center (200 Liberty)', 1000057, 150), two, tower('3 World Financial Center (200 Vesey)', 1000059, 183), tower('4 World Financial Center (250 Vesey)', 1000060, 146)]


def buildings(): return [f() for f in (one_wtc, three_wtc, four_wtc, seven_wtc, oculus, spruce, leonard, chase_plaza, one_liberty, long_lines)] + financial()
