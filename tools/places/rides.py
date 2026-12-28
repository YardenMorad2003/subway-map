"""Things that belong to the skyline: the Statue of Liberty's figure, the rides of Coney Island, the Unisphere, the New York State Pavilion, the towers of Ellis Island.

Places, outlines and the lines of the tracks were read by eye from the city's photo from above (2024), to about a metre. Heights are published ones: Wonder Wheel 45.7 m, Cyclone 26 m, Parachute Jump 76 m,
Thunderbolt 35 m, Unisphere 42.7 m, Pavilion towers 69 m, Liberty 46 m from heel to torch. The hills between the highest points of the coasters, bracing, cars, colours and small rides were shaped by hand from general knowledge, not surveyed.
The continents come from Natural Earth (public domain) through the npm package world-atlas, land-110m.json, put into land.json by land() below.
"""
import json
import os

import numpy as np

from clay import Clay, rot, smooth, tidy
from kit import Mesh, Solid, fewer, part, put, tone, unit

# Buildings of site/data/d whose first corner lies within so many metres of these places are left out: the shapes here stand in for them.
GONE = [(-2914.2, -17435.8, 3.), (-2322.4, -17218.5, 3.), (8882.7, 1548.3, 3.), (8906.3, 1579.0, 3.)]
HERE = os.path.dirname(os.path.abspath(__file__)); sin, cos, pi = np.sin, np.cos, np.pi; V = lambda *v: np.array(v, float)


def bars(l, n=4):
    """Many thin bars as one mesh with few corners: rows of (from, to, thickness, tone), or (path, closed, thickness, tone) for a bent one; n-sided, with open ends."""
    v, f, t, q = [], [], [], 0; g = -(np.arange(n) + .5) / n * 2 * pi; wide = 1 / cos(pi / n) / 2
    for a, b, w, c in l:
        if isinstance(b, bool):
            p = np.asarray(a, float); d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
            if not b: d[0], d[-1] = p[1] - p[0], p[-1] - p[-2]
            m = np.cross(d, np.roll(d, 1, 0)).sum(0); m = unit(m) if np.linalg.norm(m) > 1e-6 * (d ** 2).sum() else V(0, 0, 1)
            if abs(unit(d) @ m).max() > .97: m = V(.36, .8, .48)
            s = unit(np.cross(d, m)); u = unit(np.cross(s, d)); r = w * wide; v.append((p[:, None] + r * (s[:, None] * cos(g)[:, None] + u[:, None] * sin(g)[:, None])).reshape(-1, 3)); k = len(p)
            for i in range(k if b else k - 1): z = (i + 1) % k; f += [x for j in range(n) for e in ((j + 1) % n,) for x in ((q + i * n + j, q + i * n + e, q + z * n + e), (q + i * n + j, q + z * n + e, q + z * n + j))]
            q += k * n; t += [c] * (k * n); continue
        a, b = V(*a), V(*b); d = unit(b - a); s = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < .95 else (1, 0, 0))); u = np.cross(s, d); o = w * wide * (np.outer(cos(g), s) + np.outer(sin(g), u)); v += [a + o, b + o]; t += [c] * (2 * n)
        for i in range(n): j = (i + 1) % n; f += [(q + i, q + j, q + n + j), (q + i, q + n + j, q + n + i)]
        q += 2 * n
    return Mesh(np.concatenate(v), f, t)


def steelwork(l): thick = [q for q in l if q[2] >= .3]; return bars([q for q in l if q[2] < .3], 3) + (bars(thick, 5) if thick else 0)
def ring(r, n, z=0., y=0., x=0., start=0.): a = start + np.arange(n) / n * 2 * pi; return np.c_[x + r * cos(a), y + r * sin(a), np.full(n, z)]
def around(p, w, t): return [(np.array(p), True, w, t)]
def along(p, w, t): return [(np.array(p), False, w, t)]


def curve(points, step, closed=True):
    """A smooth line through points, cut into steps of about so many metres."""
    p = np.asarray(points, float); n = len(p); out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = [p[(i + k) % n] if closed else p[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2)]; m = max(1, int(np.linalg.norm(c - b) / step + .5))
        for u in np.arange(m) / m: out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    if not closed: out.append(p[-1])
    return np.array(out)


# --- the Unisphere ---------------------------------------------------------------------------------------------------------
def land(topo, path=os.path.join(HERE, 'land.json')):
    """Outlines of the land from world-atlas' land-110m.json, in tenths of a degree, without the smallest islands."""
    import shapely
    d = json.load(open(topo)); (sx, sy), (ox, oy) = d['transform']['scale'], d['transform']['translate']; arcs = [np.cumsum(np.array(a), 0) * (sx, sy) + (ox, oy) for a in d['arcs']]; out = []
    for g in d['objects']['land']['geometries']:
        for poly in g['arcs']:
            p = np.concatenate([(arcs[i] if i >= 0 else arcs[~i][::-1])[:-1] for i in poly[0]]); s = shapely.Polygon(p).buffer(0).simplify(.9)
            for q in shapely.get_parts(s):
                if q.area > 18: out.append(np.round(np.array(q.exterior.coords)[:-1] * 10).astype(int).ravel().tolist())
    json.dump(out, open(path, 'w'), separators=(',', ':')); print(len(out), 'pieces of land')


def unisphere():
    import shapely
    steel, plate, dark, con = tone('b4babd', 'metal'), tone('c6cbcd', 'metal'), tone('8f979b', 'metal'), tone('a8a49a', 'stone'); R, C = 18.3, 24.4; tilt = rot(0, -23.4, 0).astype(float)
    def globe(lon, lat, r=R): lon, lat = np.broadcast_arrays(lon, lat); return np.stack([r * cos(np.radians(lat)) * cos(np.radians(lon)), r * cos(np.radians(lat)) * sin(np.radians(lon)), r * sin(np.radians(lat))], -1) @ tilt.T + (0, 0, C)
    pieces = [shapely.Polygon(np.reshape(p, (-1, 2)) / 10).buffer(0) for p in json.load(open(os.path.join(HERE, 'land.json')))]; ice = lambda p: p.bounds[3] < -60
    def plates(cell, thick, few):
        """The land, cut into cells so that it follows the ball, as a sheet with an edge."""
        import mapbox_earcut as ear
        v, f, t, n = [], [], [], 0
        for p in pieces:
            p = shapely.segmentize(p.simplify(few), cell); x0, y0, x1, y1 = p.bounds; names, F = {}, []
            for i in np.arange(np.floor(x0 / cell) * cell, x1, cell):
                for j in np.arange(np.floor(y0 / cell) * cell, y1, cell):
                    for q in shapely.get_parts(p.intersection(shapely.box(i, j, i + cell, j + cell))):
                        if q.geom_type != 'Polygon' or q.area < .05: continue
                        c = np.array(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]; T = ear.triangulate_float64(c, np.array([len(c)], np.uint32)).reshape(-1, 3); k = [names.setdefault((round(x, 2), round(y, 2)), len(names)) for x, y in c]
                        for a, b, d in T: F.append([k[a], k[b], k[d]] if (c[b, 0] - c[a, 0]) * (c[d, 1] - c[a, 1]) > (c[b, 1] - c[a, 1]) * (c[d, 0] - c[a, 0]) else [k[d], k[b], k[a]])
            c = np.array(list(names)); F = np.array(F); m = len(c); v += [globe(c[:, 0], c[:, 1], R + thick), globe(c[:, 0], c[:, 1], R + .03)]; e = {(a, b) for q in F.tolist() for a, b in zip(q, q[1:] + q[:1])}; e = np.array([q for q in sorted(e) if q[::-1] not in e])
            f += [F + n, F[:, ::-1] + n + m, np.c_[e[:, 0] + m, e[:, 1] + m, e[:, 1]] + n, np.c_[e[:, 0] + m, e[:, 1], e[:, 0]] + n]; t += [plate] * m + [dark] * m; n += 2 * m
        return tidy(Mesh(np.concatenate(v), np.concatenate(f), t), [500, 250, 125][(cell > 10) + (cell > 20)])
    def grid(dlon, dlat, seg, w, n):
        l = []
        for lon in np.arange(0, 360, dlon): p = globe(lon, np.linspace(-80, 80, seg)); l += along(p, w, steel)
        for lat in np.arange(-80, 81, dlat): p = globe(np.linspace(0, 360, (36 if seg == 17 else 2 * seg) if abs(lat) < 65 else 18, endpoint=False), lat); l += around(p, w * (1.5 if lat == 0 else 1), steel)
        return l
    def orbits(seg, w):
        l = []
        for k, (a, b) in enumerate(((62, 10), (38, 130), (75, 250))): p = ring(R * 1.13, seg) @ rot(a, 0, b).astype(float).T + (0, 0, C); l += around(p, w, steel); i = int(seg * (.12 + .3 * k)); l += [(p[i], globe(*sky(p[i], C)), w * .5, steel)] if w < .2 else []
        return l
    def sky(p, c): q = unit(p - V(0, 0, c)) @ tilt; return np.degrees(np.arctan2(q[1], q[0])), np.degrees(np.arcsin(q[2]))
    def foot(n, fine):
        """Three legs that open upwards like a trumpet, on a low round block."""
        s = Solid(); s.turned([(6.3, -.2), (6.3, .75), (6., .9), (0, 1.0)] if fine else [(6., -.2), (6., .9), (0, .9)], n, con)
        for k in range(3):
            a = pi / 2 + k * 2 * pi / 3; line = [(4.4, 0, .8, 1.25, .8), (3.3, 0, 2.0, .85, .7), (2.7, 0, 3.4, .68, .6), (2.6, 0, 4.8, .68, .55), (3.2, 0, 6.3, .85, .5), (4.7, 0, 7.8, 1.2, .45), (6.4, 0, 8.8, 1.6, .4), (8.4, 0, 9.5, 2.1, .3)] if fine else [(3.9, 0, .8, 1.0, .75), (2.4, 0, 4., .7, .5), (7.4, 0, 9.4, 1.5, .4)]
            r = [np.array([(d * cos(a) - e * sin(a), d * sin(a) + e * cos(a), z) for d, e, z in ((x - h, -w, z), (x + h, -w, z - h * .4), (x + h, w, z - h * .4), (x - h, w, z))]) for x, _, z, w, h in line]; s.loft(r, dark, 'b')
        return s.mesh(30)
    # Struts from the foot to the globe, close up.
    legs = [((7.2 * cos(a), 7.2 * sin(a), 9.2), (8.6 * cos(a + e), 8.6 * sin(a + e), C - np.sqrt(R * R - 8.6 ** 2)), .28, dark) for a in pi / 2 + np.arange(3) * 2 * pi / 3 for e in (-.35, 0, .35)]
    part('unisphere', (plates(10, .36, 1.4) + bars(grid(15, 10, 17, .2, 3) + orbits(72, .16) + legs, 3) + foot(24, True), 330), (plates(30, .55, 3) + bars(grid(30, 20, 9, .34, 3) + orbits(48, .17), 3) + foot(8, False), 1900), (plates(45, .6, 8) + bars(grid(60, 40, 6, .7, 3) + orbits(18, .45), 3), 14000), step=(.035, .08, .2), shade=False)
    spray = tone('b8b8b8', 'spray'); s, g = Solid(), Solid(); s.pipe([(0, y, z) for y, z in ((0, .1), (.5, 2.6), (1.2, 4.6), (2., 5.3), (2.9, 4.2), (3.6, 1.8), (3.9, .1))], [.05, .12, .24, .4, .52, .6, .75], 6, spray); g.pipe([(0, 0, 0), (0, 1.2, 4.6), (0, 3.9, 0)], [.2, .6, 1.4], 3, spray)
    part('fountain jet', (s, 160), (g, 900), shade=False, step=.01); put('unisphere', 8864.5, 1821, 0, seed=NIGHT)
    for i in range(36): a = i * 10; put('fountain jet', 8864.5 + 29.3 * sin(np.radians(a)), 1821 - 29.3 * cos(np.radians(a)), a)   # a ring of them, leaning in


NIGHT = 128


# --- Coney Island ----------------------------------------------------------------------------------------------------------
LETTERS = dict(W=[(0, 1, .25, 0), (.25, 0, .5, .7), (.5, .7, .75, 0), (.75, 0, 1, 1)], O=[(.1, 0, .9, 0), (.9, 0, .9, 1), (.9, 1, .1, 1), (.1, 1, .1, 0)], N=[(.1, 0, .1, 1), (.1, 1, .9, 0), (.9, 0, .9, 1)], D=[(.1, 0, .1, 1), (.1, 1, .6, 1), (.6, 1, .9, .7), (.9, .7, .9, .3), (.9, .3, .6, 0), (.6, 0, .1, 0)], E=[(.9, 0, .1, 0), (.1, 0, .1, 1), (.1, 1, .9, 1), (.1, .5, .7, .5)], R=[(.1, 0, .1, 1), (.1, 1, .9, 1), (.9, 1, .9, .5), (.9, .5, .1, .5), (.4, .5, .9, 0)], H=[(.1, 0, .1, 1), (.9, 0, .9, 1), (.1, .5, .9, .5)], L=[(.1, 1, .1, 0), (.1, 0, .9, 0)],
               C=[(.9, 1, .1, 1), (.1, 1, .1, 0), (.1, 0, .9, 0)], Y=[(0, 1, .5, .5), (1, 1, .5, .5), (.5, .5, .5, 0)], I=[(.5, 0, .5, 1)], S=[(.9, 1, .1, 1), (.1, 1, .1, .5), (.1, .5, .9, .5), (.9, .5, .9, 0), (.9, 0, .1, 0)], A=[(0, 0, .5, 1), (.5, 1, 1, 0), (.2, .4, .8, .4)])
def words(text, x, y, z, high, w, t, gap=.35):
    """Lettering of bars, centred at x, read from the front (from +y)."""
    wide = high * .72; step = wide * (1 + gap); x0 = x + (len(text) * step - wide * gap) / 2; return [((x0 - i * step - wide * a, y, z + high * b), (x0 - i * step - wide * c, y, z + high * d), w, t) for i, k in enumerate(text) if k in LETTERS for a, b, c, d in LETTERS[k]]


def cabin(s, x, y, z, w, d, h, body_, frame, roof, fine):
    """A car of the wheel: a tub, posts with netting between them, and a roof."""
    s.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h * .42, body_, '' if fine else 'd')
    if fine:
        for i in (-1, 1):
            for j in (-1, 1): s.beam((x + i * (w / 2 - .05), y + j * (d / 2 - .05), z + h * .42), (x + i * (w / 2 - .05), y + j * (d / 2 - .05), z + h * .92), .09, frame)
        s.box(x - w / 2 + .1, x + w / 2 - .1, y - d / 2 + .1, y + d / 2 - .1, z + h * .42, z + h * .5, tone('2a2c2e'), 'd')
        for j in (-1, 1): s.beam((x - w / 2, y + j * (d / 2 - .04), z + h * .66), (x + w / 2, y + j * (d / 2 - .04), z + h * .66), .05, frame)
    else: s.box(x - w / 2 + .1, x + w / 2 - .1, y - d / 2 + .1, y + d / 2 - .1, z + h * .42, z + h * .92, tone('3a3d40'), 'du')
    r = lambda e, u: [(x - w / 2 - e, y - d / 2 - e, u), (x + w / 2 + e, y - d / 2 - e, u), (x + w / 2 + e, y + d / 2 + e, u), (x - w / 2 - e, y + d / 2 + e, u)]; s.loft([r(.1, z + h * .9), r(.12, z + h * .95), r(-.3 * w, z + h * 1.08)], roof, 'ab' if fine else 'b')


def wonder_wheel():
    white, green, blue, dark = tone('e4e6e2', 'metal'), tone('3f9c86', 'metal'), tone('2b5fa8'), tone('2c3032', 'metal'); red, yellow, cream = tone('c4261f'), tone('e9b81f'), tone('ece6d4'); pink, lamp, cyan = tone('ff2f6a', 'neon'), tone('ffe6a0', 'lamp'), tone('38d8ff', 'neon'); R, r1, r2, C, D = 20.4, 17.6, 8.2, 25.1, 1.45; P = lambda a, r, y: V(r * sin(a), y, C + r * cos(a))
    def frame(level):
        n, k, u = [(48, 1., 4), (24, 1.4, 3), (16, 2.2, 3), (12, 4.2, 3)][level]; l = []; A = np.arange(n) / n * 2 * pi; sides = (-D, D) if level < 3 else (0,)
        for y in sides:
            for r, w, t in ((R, .24, white), (r1, .18, green), (r2, .18, green)): l += around([P(a, r, y) for a in (A if r > 9 or level > 1 else A[::2])], w * k, t)
            for i, a in enumerate(A[:: max(1, n // 16)] if level < 3 else A[::2]): l.append((P(a, 1., y), P(a, R, y), (.24 if i % 2 == 0 else .16) * k, white if i % 2 == 0 else green))
            if level < 2:
                for i in range(n): l.append((P(A[i], R if i % 2 else r1, y), P(A[(i + 1) % n], r1 if i % 2 else R, y), .11 * k, green))
                for i in range(16): a, b = i / 16 * 2 * pi, (i + 1) / 16 * 2 * pi; l.append((P(a, r2 if i % 2 else 1.2, y), P(b, 1.2 if i % 2 else r2, y), .10 * k, green))
        if level < 2:
            for a in A[:: 1 + level]: l += [(P(a, r, -D), P(a, r, D), .12 * k, green) for r in (R, r1)[: 2 - level]]
        if level == 0:   # the rails in which the inner cars roll to and fro
            for i in range(8):
                m = (i + .5) / 8 * 2 * pi; q = [P(m + e, r, 0) for e, r in ((-.27, 9.4), (-.33, 12), (-.27, 14.8), (-.1, 16.6), (.13, 16.4), (.29, 14.4), (.2, 12), (.24, 9.7), (.02, 8.7))]; q = curve(q, 1.5)
                for y in (-D + .12, D - .12): l += around(q + (0, y, 0), .13, blue)
        l += [(P(a, R + .22, y), P(b, R + .22, y), .10 * k, pink) for y in sides for a, b in zip(A, np.roll(A, -1))] if level < 3 else around([P(a, R + 1.6, 0) for a in A], 1.4, pink)
        if level < 3: l += [(P(a, 1.6, y * 1.12), P(a, 7.6, y * 1.12), .10 * k, cyan) for y in sides for a in np.arange(16) / 16 * 2 * pi]
        return l
    def stand(level):
        k = [1, 1.3, 2, 4.][level]; l = []
        for y in (-1, 1) if level < 3 else (0,):
            F = lambda e, u: V(e * 9.5 * (1 - u), y * (2.1 + 2.9 * (1 - u)), C * u)
            for e in (-1, 1):
                l.append((F(e, 0), F(e, 1), .42 * k, white)); l.append((F(e * .35, 0), F(e * .35, .98), .3 * k, white)) if level < 3 else None
                if level < 2: l += [(F(e * (1 if i % 2 else .35), u), F(e * (.35 if i % 2 else 1), u + .115), .13 * k, white) for i, u in enumerate(np.arange(0, .92, .115))]
            if level < 2: l += [(F(-1, u), F(1, u), .16 * k, white) for u in (.25, .5, .72)]
        return l
    def cars(level):
        s = Solid(); W, H = (1.75, 2.5)
        for i in range(8): p = P((i + .0) / 8 * 2 * pi, R - 1.35, 0); cabin(s, p[0], 0, p[2] - H * .75, W, 2.1, H, cream, green, green, level == 0)
        for i in range(8):
            m = (i + .5) / 8 * 2 * pi
            for j, (e, r) in enumerate(((-.17, 10.2), (.12, 15.0)) if cos(m) < 0 else ((-.10, 15.3), (.14, 10.4))): p = P(m + e, r, 0); cabin(s, p[0], 0, p[2] - H * .75, W, 2.1, H, [red, blue, yellow, red][(i * 2 + j) % 4], cream, [blue, red, red, yellow][(i * 2 + j) % 4], level == 0)
        return s.mesh(20)
    hub = Solid(); q = lambda y, r: [(r * cos(a), y, C + r * sin(a)) for a in -np.arange(16) / 16 * 2 * pi]; hub.loft([q(-2.5, .5), q(-1.9, 1.3), q(1.9, 1.3), q(2.5, .5)], dark, 'ab'); hub.sheet([(x, 2.06, z) for x, z in ((-5.6, C - 2.2), (5.6, C - 2.2), (5.6, C + 2.2), (-5.6, C + 2.2))], tone('1d3f7c')); hub.sheet([(x, -2.06, z) for x, z in ((5.6, C - 2.2), (-5.6, C - 2.2), (-5.6, C + 2.2), (5.6, C + 2.2))], tone('1d3f7c'))
    name = words('WONDER', 0, 2.16, C + .25, 1.55, .17, lamp) + words('WHEEL', 0, 2.16, C - 1.85, 1.55, .17, lamp); back = [((-a[0], -a[1], a[2]), (-b[0], -b[1], b[2]), w, t) for a, b, w, t in name]
    bulbs = Solid(); box = lambda p, w, t: bulbs.box(p[0] - w, p[0] + w, p[1] - w, p[1] + w, p[2] - w, p[2] + w, t); [box(P(a, r, y), .09, lamp) for y in (-D - .2, D + .2) for a in np.arange(48) / 48 * 2 * pi for r in (r1,)]
    part('wonder wheel', (steelwork(frame(0) + stand(0) + name + back) + cars(0) + hub.mesh() + bulbs.mesh(), 330), (bars(frame(1) + stand(1), 3) + bars(name + back, 3) + cars(1), 1900), (bars(frame(3) + stand(3), 3), 12000), step=(.015, .05, .2), shade=False)
    put('wonder wheel', -2462.5, -17319.6, 174.2, seed=NIGHT)


def cyclone():
    """The line was read from the photo turned a quarter: across, down (in its pixels) and a height in metres."""
    at = lambda px, py, z: V(-2310 - (py - 110) / 11.07, -17170 - (px - 56) / 11.1, z); O = V(-2338, -17256, 0)
    line = [(1240, 560, 3), (1420, 594, 4.5), (1600, 612, 6), (1735, 612, 7.5), (1795, 565, 8.5), (1812, 500, 9), (1790, 430, 9.5), (1730, 387, 10), (1600, 383, 11.5), (1300, 351, 15), (900, 325, 20), (560, 290, 25), (430, 266, 26), (340, 262, 25.6), (268, 285, 25), (226, 345, 24.2), (222, 420, 23), (265, 482, 20), (335, 500, 14), (430, 486, 7.5), (560, 458, 4), (700, 412, 6), (820, 377, 10), (940, 366, 13), (1050, 378, 13.6), (1180, 432, 12.5), (1330, 510, 12), (1500, 583, 13), (1640, 602, 14.6), (1740, 578, 15), (1784, 505, 14.5), (1765, 435, 13.6), (1690, 402, 11), (1560, 405, 5.5), (1420, 372, 3.2), (1200, 362, 7.5), (960, 345, 12.5), (700, 316, 15), (480, 290, 16.4), (360, 287, 16.6), (290, 312, 16.2), (254, 375, 15.6), (270, 438, 14.6), (345, 476, 11), (480, 476, 6), (640, 437, 3.4), (800, 404, 6.5), (960, 393, 9.4), (1110, 420, 7.2), (1250, 492, 4.2), (1370, 560, 6), (1440, 582, 7.6), (1500, 545, 7.8), (1512, 475, 7.4), (1480, 412, 6.6), (1400, 390, 4.4), (1280, 384, 3), (1150, 400, 5), (1040, 420, 5.6), (900, 425, 4.4), (760, 440, 3), (820, 432, 2.4), (980, 440, 1.8), (1120, 500, 2)]
    white, plank, red, rail = tone('e2dfd6', 'wood'), tone('8a7b69', 'wood'), tone('a8261e', 'metal'), tone('c9372c', 'metal'); p = np.array([at(*q) for q in line]) - O; path = curve(p, 1.0)
    def track(step, level):
        q = curve(p, step); n = len(q); d = np.roll(q, -1, 0) - np.roll(q, 1, 0); s = unit(np.c_[d[:, 1], -d[:, 0], np.zeros(n)]); w = [1.15, 1.2, 1.5][level]; h = [.3, .4, 1.][level]; k = np.arange(n); e = (k + 1) % n
        strip = lambda a, b, c: Mesh(np.concatenate([a, b]), np.concatenate([np.c_[k, k + n, e + n], np.c_[k, e + n, e]]), [c] * (2 * n)); L, R = q - s * w, q + s * w; under = (0, 0, h)
        m = (strip(R - under, L - under, plank) if level < 2 else 0) + strip(L, R, plank if level < 2 else red) + strip(R + (0, 0, .1), R - under, white) + strip(L - under, L + (0, 0, .1), white); l = []
        if level == 0: l += [(q + s * .5 * e + (0, 0, .1), True, .14, rail) for e in (-1, 1)]
        if level < 2: l += [(q + s * w * e + (0, 0, .95), True, .10 + .06 * level, red) for e in ((-1, 1) if level == 0 else (1,))]
        return m + bars(l, 3) if l else m
    def trestle(step, thick, level):
        """Pairs of posts under the track with ledgers and braces, as carpenters build them; nobody has counted the real ones."""
        q = curve(p, step); n = len(q); d = np.roll(q, -1, 0) - np.roll(q, 1, 0); s = unit(np.c_[d[:, 1], -d[:, 0], np.zeros(n)]); l = []; storey = [3.4, 4.2, 7, 12][level]
        for i in range(n):
            j = (i + 1) % n; h, w = q[i][2] - .3, 1.15 + max(0, q[i][2] - 6) * .03; foot = lambda i, e, z: V(*(q[i] + s[i] * e * (w + (q[i][2] - z) * .02))[:2], z)
            for e in (-1, 1): l.append((foot(i, e, 0), foot(i, e, h + (1.25 if level == 0 else 0)), .24 * thick, white))
            floors = np.arange(storey, h - 1., storey)
            for k, z in enumerate(floors):
                l.append((foot(i, -1, z), foot(i, 1, z), .16 * thick, white))
                if z < q[j][2] - .5: l += [(foot(i, e, z), foot(j, e, z), .16 * thick, white) for e in ((-1, 1)[(k + i // 3) % 2],)]
                if level == 0: l.append((foot(i, 1 if (k + i) % 2 else -1, z - storey), foot(i, -1 if (k + i) % 2 else 1, z), .12, white))
            if h > storey * 1.5 and i % 3 == 0 and level < 2: z = min(h, q[j][2] - .3); l.append((foot(i, 1, 0), foot(j, 1, min(z, storey * 2)), .14 * thick, white))
        return bars(l, 3)
    def train(level):
        s = Solid(); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; start = u[np.argmin(np.linalg.norm(path - p[10], axis=1))]
        for c in range(3 if level == 0 else 1):
            i = np.searchsorted(u, start - c * 5.6); a, b = path[i - 2], path[i + 2]; f = unit(b - a); r = unit(np.cross(f, (0, 0, 1))); up = np.cross(r, f); m = (a + b) / 2 + up * .25; g = lambda x, y, z: m + r * x + f * y + up * z; L = 2.45 if level == 0 else 8.
            pr = [[g(-.62, y, z0), g(.62, y, z0), g(.66, y, z0 + .4), g(.56, y, h), g(-.56, y, h), g(-.66, y, z0 + .4)] for y, z0, h in ((-L, .1, .75), (L - .6, .1, .85), (L, .2, .55))]; s.loft([np.array(v) for v in pr], tone(['b81d1a', '1f4fa0', 'b81d1a'][c]), 'ab')
            if level == 0:
                for y in np.arange(-L + .35, L - .7, .92): s.loft([np.array([g(-.55, y, .75), g(.55, y, .75), g(.55, y + .16, .75), g(-.55, y + .16, .75)]), np.array([g(-.5, y - .12, 1.35), g(.5, y - .12, 1.35), g(.5, y, 1.35), g(-.5, y, 1.35)])], tone('5a1512'), 'b')
        return s.mesh(30)
    station = Solid(); c0 = at(430, 385, 0) - O; hall = Solid(); hall.box(-4.2, 4.2, -14, 14, 0, 4.2, tone('d9d2c0'), 'd'); hall.loft([[(-5, -14.6, 4.2), (5, -14.6, 4.2), (5, 14.6, 4.2), (-5, 14.6, 4.2)], [(-.2, -14.6, 6), (.2, -14.6, 6), (.2, 14.6, 6), (-.2, 14.6, 6)]], tone('8f9190', 'metal'), 'ab'); hall.box(4.2, 4.3, -11, 11, 1, 3, tone('b0231c'), 'l'); station.put(hall, c0[0], c0[1], 0, 14)
    part('cyclone', (trestle(4.9, 1.08, 0) + track(3.3, 0) + train(0) + station.mesh(), 330), (trestle(11.5, 1.8, 1) + track(7.6, 1) + train(1) + station.mesh(), 1700), (trestle(32, 4, 3) + track(24, 2), 9000), step=(.05, .1, .3), shade=False); put('cyclone', *O[:2])


def coaster(name, line, O, look, step, posts, gauge=.55, reach=(280, 1500, 8000)):
    """A steel coaster: a spine, two rails, ties, and single posts. line: (x, y, height, how far the rider leans, in degrees)."""
    rail, spine, post = look; p = np.array(line, float); p[:, :2] -= O[:2]
    def built(st, k, level):
        q4 = curve(p, st); q = q4[:, :3]; n = len(q); d = unit(np.roll(q, -1, 0) - np.roll(q, 1, 0)); l = []; h = d.copy(); h[:, 2] = 0
        side = np.c_[d[:, 1], -d[:, 0], np.zeros(n)]; bad = np.linalg.norm(side, axis=1) < .25; way = unit(np.where(np.linalg.norm(side, axis=1)[:, None] > 1e-6, side, (1, 0, 0)))
        for i in range(n):   # where the track stands upright, it keeps the direction it came with
            if bad[i] or way[i] @ way[i - 1] < -.2 and i: way[i] = way[i - 1]
        way = unit(way - d * (way * d).sum(1)[:, None]); up = np.cross(way, d); a = np.radians(q4[:, 3])[:, None]; s = way * cos(a) + up * sin(a); u = np.cross(s, d); low = q - u * .55; l.append((low, True, .34 * k, spine)); l += [(q + s * gauge * e, True, .14 * k, rail) for e in (-1, 1)] if level < 2 else []
        for i in range(n):
            if level == 0: l.append(([q[i] + s[i] * gauge, low[i], q[i] - s[i] * gauge], False, .10, rail))
        m = max(1, round(posts * (1 + .7 * level) / st)); every = []
        for i in range(0, n, m):
            if low[i][2] > 1.2 and u[i][2] > .2: every.append((V(low[i][0], low[i][1], 0), low[i], (.34 if low[i][2] < 12 else .5) * k, post))
            elif low[i][2] > 1.2 and level < 2: o = s[i].copy(); o[2] = 0; o = unit(o + 1e-9) * 3.2; every.append((V(low[i][0] + o[0], low[i][1] + o[1], 0), V(low[i][0] + o[0], low[i][1] + o[1], low[i][2]), .5 * k, post)); every.append((V(low[i][0] + o[0], low[i][1] + o[1], low[i][2]), low[i], .3 * k, post))
        return bars(l, 3) + (bars(every, 5 if level == 0 else 3) if every else 0)
    return [(built(3.6, 1, 0), reach[0]), (built(6.5, 1.6, 1), reach[1]), (built(12, 4, 2), reach[2])]


def thunderbolt():
    at = lambda px, py, z, lean=0: (-2700 - (py - 75) / 7.53, -17170 - (px - 38) / 7.545, z, lean); O = V(-2727, -17300, 0)
    line = [at(1760, 212, 2.2), at(1890, 200, 2.4), at(1945, 178, 2.6, 30), at(1948, 148, 2.8, 30), at(1905, 134, 3), at(1850, 138, 3.4), at(1822, 141, 7), at(1816, 142, 18), at(1816, 142, 28), at(1800, 144, 34), at(1772, 146, 34.6), at(1748, 149, 30), at(1740, 150, 18), at(1728, 153, 8), at(1690, 160, 3), at(1620, 178, 2.6), at(1555, 192, 8), at(1512, 198, 17), at(1545, 204, 27), at(1590, 208, 26), at(1620, 211, 16), at(1580, 214, 6), at(1500, 216, 3), at(1380, 216, 7), at(1290, 217, 15, 60), at(1200, 240, 19, 30), at(1110, 300, 12, 10), at(1000, 333, 4), at(850, 322, 7), at(700, 303, 13), at(600, 320, 12), at(500, 385, 6), at(400, 411, 5), at(300, 400, 12), at(200, 374, 20), at(130, 372, 23, 60), at(102, 405, 20, 100), at(135, 438, 12, 50), at(210, 434, 5), at(290, 375, 4), at(450, 322, 9), at(600, 305, 5), at(760, 282, 9, 90), at(880, 268, 9, 20), at(985, 262, 4), at(1110, 300, 4), at(1300, 290, 7), at(1450, 262, 3.4), at(1600, 236, 5), at(1700, 224, 2.6)]
    orange, deep, white = tone('ef7a3c', 'metal'), tone('d9632b', 'metal'), tone('e8e6df', 'metal'); v = coaster('thunderbolt', line, O, (orange, deep, white), 2, 11)
    x, y = np.array(at(1786, 145, 0)[:2]) - O[:2]; tower = lambda k, n: bars([(V(x + a, y + b, 0), V(x + a, y + b, 34), .3 * k, white) for a in (-1.2, 1.2) for b in (-3., 3.)] + [(V(x + a, y + (-3 if i % 2 else 3), z), V(x + a, y + (3 if i % 2 else -3), z + 34 / n), .16 * k, white) for a in (-1.2, 1.2) for i, z in enumerate(np.arange(n) * 34 / n)] + [(V(x - 1.2, y + b, z), V(x + 1.2, y + b, z), .16 * k, white) for b in (-3, 3) for z in np.arange(1, n + 1) * 34 / n], 4 if k == 1 else 3)
    v = [(m + tower([1, 1.6, 4][i], [10, 6, 3][i]), far) for i, (m, far) in enumerate(v)]; part('thunderbolt', *v, step=(.04, .09, .3), shade=False); put('thunderbolt', *O[:2])


def eagle():
    """The red coaster beside the wheel, its line roughly as the photo shows it."""
    q = [(-2492, -17262, 11), (-2492.6, -17280, 9), (-2492.4, -17297, 7), (-2487, -17303, 6), (-2479.5, -17299, 6.5), (-2478, -17291, 8), (-2484, -17283, 10), (-2487.5, -17274, 9), (-2484, -17268.5, 7), (-2475, -17269, 6), (-2471.5, -17276, 5), (-2475, -17282, 5), (-2482, -17284, 5), (-2488, -17290, 6), (-2488.5, -17300, 5), (-2485, -17312, 4), (-2487, -17322, 5), (-2492, -17320.5, 6), (-2493, -17313, 6), (-2486, -17309, 5), (-2476, -17306, 5), (-2469, -17300, 5), (-2467, -17285, 7), (-2466.8, -17268, 8), (-2468, -17257, 9), (-2473, -17254.5, 9), (-2476, -17259, 8), (-2475, -17266, 6), (-2470, -17274, 4), (-2469, -17290, 3), (-2473, -17303, 3), (-2482, -17308, 3), (-2490, -17303, 2.6), (-2494, -17290, 2.4), (-2494, -17265, 2.4), (-2492.5, -17249, 3), (-2488.5, -17247, 4), (-2487, -17250, 5), (-2489.5, -17253, 8)]
    O = V(-2481, -17285, 0); v = coaster('eagle', [(*p, 0) for p in q], O, (tone('d8371f', 'metal'), tone('c22d1a', 'metal'), tone('e3cf3a', 'metal')), 2, 9, reach=(200, 800, 3000)); part('red coaster', *v, step=(.04, .09, .3), shade=False); put('red coaster', *O[:2])


def parachute():
    red, dark, deck, lamp, bulb = tone('c23a2c', 'metal'), tone('8f2a21', 'metal'), tone('b8b2a6', 'stone'), tone('ff5a8a', 'neon'), tone('fff0c8', 'lamp'); T = 76.
    prof = lambda z: float(np.interp(z, [0, 8, 20, 40, 60, 70, 76], [6.6, 5.4, 4.1, 2.9, 2.2, 2.0, 1.6])); S = lambda k, z: V(prof(z) * cos(k * pi / 3), prof(z) * sin(k * pi / 3), z)
    def mast(rows, w, level):
        z = np.unique(np.round(np.r_[0, np.cumsum([prof(q) for q in np.linspace(0, T, rows)])], 3)); z = z / z[-1] * 70; l = []
        for i in range(len(z) - 1):
            for k in range(6):
                l.append((S(k, z[i]), S(k, z[i + 1]), .42 * w, red))
                if level < 3: l.append((S(k, z[i + 1]), S(k + 1, z[i + 1]), .22 * w, red)); l.append((S(k + (i % 2), z[i]), S(k + 1 - (i % 2), z[i + 1]), .20 * w, red))
                if level == 0: l.append((S(k + 1 - (i % 2), z[i]), S(k + (i % 2), z[i + 1]), .20, red))
        return l
    def crown(w, level):
        """Twelve arms, each a truss, that end in a ring from which a parachute hung."""
        l = []; n = 12
        for k in range(n):
            a = k / n * 2 * pi + pi / 12; u, s = V(cos(a), sin(a), 0), V(-sin(a), cos(a), 0); q = lambda r, e, z: u * r + s * e + (0, 0, z); end = 12.5
            for e in (-1, 1) if level < 2 else (0,): l.append((q(1.9, .5 * e, 69.5), q(end, .9 * e, 72.6), .24 * w, red))
            l.append((q(1.2, 0, 75.8), q(end, 0, 73.6), .24 * w, red))
            if level < 2:
                for i in range(4 if level == 0 else 2):
                    m = 4 if level == 0 else 2; f, g = i / m, (i + 1) / m; r0, r1 = 1.9 + (end - 1.9) * f, 1.9 + (end - 1.9) * g; lo, hi = lambda f: 69.5 + 3.1 * f, lambda f: 75.8 - 2.2 * f
                    for e in (-1, 1) if level == 0 else (1,): l.append((q(r0, e * (.5 + .4 * f), lo(f)), q(r1, 0, hi(g)), .12 * w, red)); l.append((q(r1, 0, hi(g)), q(r1, e * (.5 + .4 * g), lo(g)), .12 * w, red))
            m = 8 if level == 0 else 6; o = [q(end + 1.9 + 1.9 * cos(t), 1.9 * sin(t), 72.5) for t in np.arange(m) / m * 2 * pi]
            if level < 3: l += around(np.array(o), .17 * w, red)
            if level == 0: l += [(o[i], q(end + 1.9, 0, 73.7), .10, red) for i in range(0, m, 2)] + [(q(end, 0, 73.6), q(end + 1.9, 0, 73.7), .14, red)]
        rim = [V(12.5 * cos(a), 12.5 * sin(a), 73) for a in np.arange(12) / 12 * 2 * pi + pi / 12]; l += around(np.array(rim), .2 * w, red); l += around(ring(1.7, 6, 75.8), .25 * w, red); l.append((V(0, 0, 70), V(0, 0, 79.5), .3 * w, red)); return l
    def lights(level):
        l = [];
        for k in range(6): l += [(S(k, z) * (1.05, 1.05, 1), S(k, z + (3.4 if level else .7)) * (1.05, 1.05, 1), .16 + .10 * level, lamp) for z in np.arange(11, 70, 2.8 if level == 0 else 9)]
        l += [(V(12.6 * cos(a), 12.6 * sin(a), 72.4), V(15.4 * cos(a), 15.4 * sin(a), 72.3), .15 + .1 * level, bulb) for a in np.arange(12) / 12 * 2 * pi + pi / 12]; return l
    def house(fine):
        """The low pavilion with zigzag canopy round the feet."""
        s = Solid(); s.turned([(9.6, -.1), (9.6, .35)], 12 if fine else 6, deck, lids='b'); s.turned([(6.9, .3), (6.9, 4.1)], 6, tone('d8cfa8')); n = 12
        for k in range(n if fine else 6):
            m = n if fine else 6; a, b = k / m * 2 * pi, (k + 1) / m * 2 * pi; c = (a + b) / 2; e = lambda t, r, z: (r * cos(t), r * sin(t), z); s.sheet([e(a, 7, 4.0), e(a, 10.2, 3.7), e(c, 10.6, 4.9), e(c, 7, 5.1)][::-1], red); s.sheet([e(c, 7, 5.1), e(c, 10.6, 4.9), e(b, 10.2, 3.7), e(b, 7, 4.0)][::-1], red)
            if fine: s.beam(e(a, 9.8, .3), e(a, 9.8, 3.8), .18, dark); s.face([e(a + .08, 6.98, .9), e(b - .08, 6.98, .9), e(b - .08, 6.98, 3.2), e(a + .08, 6.98, 3.2)], tone(['2f6fb0', 'd8a326', 'b5342a'][k % 3]))
        s.turned([(7, 5.05), (0, 5.4)], 12 if fine else 6, red); return s.mesh(20)
    part('parachute jump', (steelwork(mast(17, 1, 0) + crown(1, 0)) + bars(lights(0), 3) + house(True), 360), (bars(mast(9, 1.6, 1) + crown(1.6, 1) + lights(1), 3) + house(False), 1900), (bars(mast(5, 2.8, 3) + crown(3.6, 3) + [(S(k, z) * (1.35, 1.35, 1), S(k, z + 9) * (1.35, 1.35, 1), .9, lamp) for k in (0, 2, 4) for z in (14, 34, 54)] + [(V(12.6 * cos(a), 12.6 * sin(a), 70.6), V(15.4 * cos(a), 15.4 * sin(a), 70.6), 1.1, bulb) for a in np.arange(0, 12, 2) / 12 * 2 * pi + pi / 12], 3), 15000), step=(.02, .06, .2), shade=False); put('parachute jump', -2905.6, -17437.4, 0, seed=NIGHT)


def small_rides():
    red, white, blue, yellow, teal, steel, wood, lamp = tone('c9302a'), tone('ece8de'), tone('2f66ad'), tone('e8bd2e'), tone('2fa19b'), tone('b9bec0', 'metal'), tone('8c7a63', 'wood'), tone('ffdf9a', 'lamp'); pink, gold = tone('ff4f8b', 'neon'), tone('d9b04a', 'metal')
    def roof(s, r, low, high, n, a, b, hem=.7):
        """A striped tent: a cone with a hanging hem."""
        for k in range(n):
            t = a if k % 2 else b; g, h = k / n * 2 * pi, (k + 1) / n * 2 * pi; e = lambda x, q, z: (q * cos(x), q * sin(x), z); m = (g + h) / 2; s.face([e(g, r, low), e(h, r, low), (0, 0, high)], t); s.sheet([e(g, r, low - hem * .7), e(m, r, low - hem), e(h, r, low - hem * .7), e(h, r, low), e(g, r, low)], t); s.face([e(h, r, low), e(g, r, low), (0, 0, low + .3)], white)
        s.beam((0, 0, high - .2), (0, 0, high + 1.1), .1, gold)
    def tent(a, b, inside):
        s = Solid(); roof(s, 6, 3.6, 6.6, 16, a, b); s.turned([(6.2, 0), (6.2, .3)], 16, wood, lids='b')
        for k in range(8): g = k / 8 * 2 * pi + .2; s.beam((5.7 * cos(g), 5.7 * sin(g), .3), (5.7 * cos(g), 5.7 * sin(g), 3.6), .13, white)
        s.turned([(1.1, .3), (1.1, 3.6)], 8, inside)
        for k in range(12):   # cars or horses around the middle
            g = k / 12 * 2 * pi; x, y = 4.2 * cos(g), 4.2 * sin(g); c = [red, blue, yellow, teal][k % 4]; i = Solid(); i.loft([[(-.2, -.5, .7), (.2, -.5, .7), (.2, .5, .7), (-.2, .5, .7)], [(-.26, -.65, 1.15), (.26, -.65, 1.15), (.26, .6, 1.25), (-.26, .6, 1.25)]], c, 'ab'); i.beam((0, .45, 1.1), (0, .8, 1.75), .2, c, lids=True); i.beam((0, .75, 1.72), (0, 1.1, 1.6), .16, c, lids=True); i.beam((0, 0, .3), (0, 0, 3.6), .05, gold); s.put(i, x, y, 0, np.degrees(g))
        s.turned([(6.06, 3.62), (6.06, 3.74)], 24, lamp); return s
    def plainly(a, b): s = Solid(); roof(s, 6, 3.6, 6.6, 8, a, b); s.turned([(2.6, 0), (2.6, 3.6)], 6, a); return s
    for name, a, b, c in (('tent red', red, white, yellow), ('tent blue', blue, white, red)): part(name, (tent(a, b, c), 140), (plainly(a, b), 700), step=.01, reach=2.)
    s = Solid(); s.turned([(1.4, 0), (1.2, .6), (.7, .8), (.6, 8.8)], 12, blue); s.turned([(.8, 7.6), (3.2, 8.9), (3.4, 9.9), (2.2, 10.6), (.5, 12.)], 16, lambda i, j: (red if j % 2 else white) if i > 1 else yellow); s.turned([(3.3, 8.8), (6.0, 9.2), (6.0, 9.5), (3.3, 9.7)], 16, lambda i, j: yellow if j % 2 else red); s.turned([(6.03, 9.28), (6.03, 9.42)], 32, lamp); l = []
    for k in range(24): g = k / 24 * 2 * pi; r = 5.8 if k % 2 else 4.6; a, b = V(r * cos(g), r * sin(g), 9.2), V((r + 1.1) * cos(g), (r + 1.1) * sin(g), 3.4); l += [(a, b, .035, steel)]; q = Solid(); q.box(-.25, .25, -.2, .2, 0, .08, [red, blue, yellow][k % 3]); q.box(-.25, .25, -.2, -.14, .08, .55, [red, blue, yellow][k % 3]); s.put(q, *b, np.degrees(g))
    s.turned([(8, 0), (8, .15)], 24, wood, lids='b'); g = Solid(); g.turned([(.9, 0), (.7, 8.8)], 5, blue); g.turned([(1, 7.8), (6, 9.2), (6, 9.6), (.5, 12.)], 8, red); part('swing ride', (s.mesh() + bars(l, 3), 150), (g, 800), step=.01, reach=2.)
    # A turning disc with arms, seen from far by its painted floor.
    s = Solid(); n = 16
    for k in range(n): a, b = k / n * 2 * pi, (k + 1) / n * 2 * pi; s.face([(0, 0, .9), (11.6 * cos(a), 11.6 * sin(a), .9), (11.6 * cos(b), 11.6 * sin(b), .9)], tone('d57f52') if k % 4 < 2 else tone('e4d6b2')); s.face([(11.6 * cos(b), 11.6 * sin(b), .9), (11.6 * cos(a), 11.6 * sin(a), .9), (11.6 * cos(a), 11.6 * sin(a), 0), (11.6 * cos(b), 11.6 * sin(b), 0)], white)
    s.turned([(1.6, .9), (1.3, 2.4), (.6, 3.)], 10, blue); l = [((11.5 * cos(a), 11.5 * sin(a), 1.9), (11.5 * cos(b), 11.5 * sin(b), 1.9), .06, steel) for a, b in zip(np.arange(24) / 24 * 2 * pi, np.arange(1, 25) / 24 * 2 * pi)] + [((11.5 * cos(a), 11.5 * sin(a), .9), (11.5 * cos(a), 11.5 * sin(a), 1.9), .06, steel) for a in np.arange(24) / 24 * 2 * pi]
    for k in range(6):
        a = k / 6 * 2 * pi; u = V(cos(a), sin(a), 0); l.append((V(0, 0, 2.4), u * 7.4 + (0, 0, 3.6), .4, steel)); q = Solid(); q.turned([(.3, .0), (1.5, .3), (1.7, .9), (1.6, 1.)], 10, [red, yellow, blue][k % 3], lids='a'); s.put(q, *(u * 7.4)[:2], 2.4)
    g = Solid(); g.turned([(11.6, 0), (11.6, .9), (0, .95)], 8, tone('d9a67c')); part('spinning ride', (s.mesh() + bars(l, 3), 140), (g, 700), step=.01, reach=2.)
    # A slide tower, and a drop tower.
    s = Solid(); s.turned([(2.6, 0), (2.3, 11)], 12, lambda i, j: red if j % 2 else white); roof(s, 2.9, 12.8, 15.6, 12, red, yellow, .5); l = [((2.2 * cos(a), 2.2 * sin(a), 11), (2.2 * cos(a), 2.2 * sin(a), 12.8), .1, white) for a in np.arange(6) / 6 * 2 * pi]; q = np.array([(3.4 * cos(t), 3.4 * sin(t), 10.6 - t * .66) for t in np.arange(0, 15.6, .42)])
    for a, b, i in zip(q, q[1:], range(99)): f = lambda p, r, z: (p[0] * r, p[1] * r, p[2] + z); s.sheet([f(a, .74, 0), f(b, .74, 0), f(b, 1.18, 0), f(a, 1.18, 0)], yellow); s.sheet([f(a, 1.18, 0), f(b, 1.18, 0), f(b, 1.18, .5), f(a, 1.18, .5)], blue)
    g = Solid(); g.turned([(2.6, 0), (2.3, 11), (3, 12.6), (.1, 15.6)], 6, lambda i, j: red if j % 2 else white); part('slide tower', (s.mesh() + bars(l, 3), 140), (g, 900), step=.01, reach=2.)
    l = [(V(a, b, 0), V(a, b, 42), .28, red) for a in (-1, 1) for b in (-1, 1)] + [(V(*(q := [(-1, -1), (1, -1), (1, 1), (-1, 1)])[k], z), V(*q[(k + 1) % 4], z + 2.1), .11, white) for z in np.arange(0, 42, 2.1) for k in range(4)] + [(V(-1, y, z), V(-1, y, z + 1), .12, pink) for y in (-1.25, 1.25) for z in np.arange(3, 41, 2.)]
    s = Solid(); s.block(3, 3, 42, 43.4, yellow, skip=''); s.block(6, 6, 0, .8, blue); s.block(3.6, 3.6, 13, 14.6, red, skip='')
    for k in range(4): q = Solid(); [q.box(x - .3, x + .3, 1.8, 2.3, 12.6, 14, yellow) for x in (-1.2, -.4, .4, 1.2)]; s.put(q, 0, 0, 0, 90 * k)
    g = Solid(); g.block(2.4, 2.4, 0, 43, red); part('drop tower', (bars(l, 3) + s.mesh(), 200), (g, 2600), step=.01, reach=2.)
    # Booths under striped awnings, and blue sun roofs on one post.
    for name, a, b in (('booth red', red, white), ('booth blue', teal, yellow)):
        s = Solid(); s.box(-2.6, 2.6, -1.5, 1.2, 0, 1.05, a, 'd'); s.box(-2.6, 2.6, -1.5, -1.35, 1.05, 3, b, 'd'); s.box(-2.75, 2.75, .9, 1.35, 1.05, 1.12, wood, '')
        for x in (-2.5, 2.5): s.beam((x, 1.1, 1.1), (x, 1.1, 2.9), .1, white)
        for k in range(10): x, X = -2.8 + k * .56, -2.24 + k * .56; t = a if k % 2 else b; s.sheet([(x, -1.7, 3.7), (X, -1.7, 3.7), (X, 1.9, 2.8), (x, 1.9, 2.8)][::-1], t); s.sheet([(X, 1.9, 2.4), (x, 1.9, 2.4), (x, 1.9, 2.8), (X, 1.9, 2.8)], t)
        for k in range(7): x = -2.2 + k * .73; s.block(.4, .3, 1.5 + (k % 2) * .5, 1.95 + (k % 2) * .5, [yellow, blue, red][k % 3], x=x, y=-1.15, skip='')
        s.box(-2.5, 2.5, 1.0, 1.08, 2.62, 2.7, lamp); g = Solid(); g.box(-2.6, 2.6, -1.5, 1.2, 0, 2.8, a, 'd'); g.face([(2.8, -1.7, 3.7), (-2.8, -1.7, 3.7), (-2.8, 1.9, 2.7), (2.8, 1.9, 2.7)], b); part(name, (s, 90), (g, 450), step=.005, reach=1.5)
    s = Solid(); s.beam((0, 0, 0), (0, 0, 3.6), .16, white); h = 2.45; [s.sheet([(a * h, b * h, 2.7), (c * h, d * h, 2.7), (0, 0, 3.9)], tone('4f86c2')) for a, b, c, d in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1))]; part('sun roof', (s, 300), step=.005, shade=False)
    # The gate of the park: two towers with a round sign of lamps between them.
    s = Solid()
    for x in (-6, 6): s.turned([(1.5, 0), (1.5, .8), (1.1, 1.), (1.0, 8.5), (1.5, 9.), (1.5, 9.6), (.9, 10.4), (.55, 12.2), (.08, 14.2)], 12, lambda i, j: [white, red][j % 2] if i in (3,) else yellow if i in (4, 5) else blue, x=x)
    r = [(6.0 * cos(a), 0, 8.3 + 3.2 * sin(a)) for a in np.linspace(0, pi, 15)]; s.pipe(r, .42, 6, red); s.pipe([(x, .45, z) for x, _, z in r], .09, 4, lamp); q = Solid(); q.turned([(0, -.25), (2.1, -.25), (2.1, .25), (0, .25)], 24, yellow); s.l += [(p[:, [0, 2, 1]][::-1] + (0, 0, 9.2), t) for p, t in q.l]
    face = [((1.2 * cos(a) + 0, .32, 9.1 + 1.2 * sin(a)), (1.2 * cos(b), .32, 9.1 + 1.2 * sin(b)), .13, red) for a, b in zip(np.linspace(3.5, 5.9, 7), np.linspace(3.9, 6.3, 7))] + [((e * .7 - .15, .32, 9.8), (e * .7 + .15, .32, 9.8), .4, blue) for e in (-1, 1)]; part('fair gate', (s.mesh() + bars(face, 3), 400), step=.01, reach=2.)
    # The boardwalk's railing and lamps, 12 m at a time.
    s = Solid(); l = [((-6 + k * 2, 0, 0), (-6 + k * 2, 0, 1.05), .08, steel) for k in range(6)] + [((-6, 0, z), (6, 0, z), .06, steel) for z in (.35, .7, 1.05)]; part('boardwalk rail', (bars(l, 3), 120), shade=False, step=.005)
    for x, y, name, k, t in [(-2453, -17257, 'tent blue', 1.2, 0), (-2412.5, -17326.5, 'tent red', .95, 0), (-2475, -17361, 'tent red', 1., 10), (-2452, -17366, 'tent blue', .8, 0), (-2490.5, -17371, 'tent blue', .72, 0), (-2397, -17184.5, 'tent red', .8, 0), (-2398.5, -17212, 'tent red', .6, 20), (-2423.5, -17264.5, 'swing ride', 1., 0), (-2424, -17376, 'swing ride', 1.05, 9), (-2410.5, -17286, 'spinning ride', 1., 0), (-2419, -17306.5, 'spinning ride', .5, 0), (-2401.5, -17308, 'spinning ride', .5, 30), (-2433, -17337, 'tent red', .75, 0), (-2433, -17297, 'slide tower', .8, 0),
                          (-2392, -17245, 'spinning ride', .5, 0), (-2397.5, -17260.5, 'tent red', .55, 0), (-2382.5, -17259, 'swing ride', .6, 0), (-2479, -17375.5, 'spinning ride', .4, 0), (-2438.5, -17318.5, 'slide tower', .7, 0), (-2388, -17345, 'spinning ride', .42, 0), (-2424.5, -17348.5, 'sun roof', .9, 0), (-2418, -17351, 'sun roof', 1.1, -6), (-2411.5, -17351.5, 'sun roof', 1.1, -6), (-2418.5, -17358, 'sun roof', 1.1, -6), (-2412, -17358.5, 'sun roof', 1.1, -6), (-2559.5, -17336.5, 'sun roof', 1.5, 39), (-2549.5, -17336, 'sun roof', 1.5, 39), (-2558.5, -17366.5, 'sun roof', 1.5, 39), (-2548.5, -17366, 'sun roof', 1.5, 39),
                          (-2611, -17329, 'tent red', 1., 0), (-2673.5, -17392.5, 'drop tower', .75, -6), (-2669, -17411, 'swing ride', 1.1, 0), (-2612, -17324, 'fair gate', 1., -5), (-2396.5, -17177.5, 'fair gate', 1., -5), (-2397.5, -17319.5, 'spinning ride', .3, 0)]: put(name, x, y, t, 0, k, seed=NIGHT if 'sun' not in name else 0)
    for i, (x, y, t) in enumerate([(-2447, -17380.5, 172), (-2437, -17381.5, 172), (-2408, -17377, 172), (-2391, -17330, 84), (-2391.5, -17338, 84), (-2440, -17352, -96), (-2440.6, -17360, -96), (-2429, -17310, 84), (-2429.6, -17318, 84), (-2404, -17334, 84), (-2404.6, -17342, 84), (-2464, -17352, 174), (-2472, -17351, 174), (-2389, -17275, 84), (-2388, -17268, 84), (-2404, -17245, -6), (-2412, -17244, -6)]): put(['booth red', 'booth blue'][i % 2], x, y, t, seed=NIGHT + i)


def build_rail():
    """The edge of the boardwalk towards the beach, from the photo: a line of rails."""
    a, b = V(-2900, -17468.5, 0), V(-2300, -17407.5, 0); d = unit(b - a); n = int(np.linalg.norm(b - a) / 12); t = np.degrees(np.arctan2(d[1], d[0]))
    for i in range(n):
        p = a + d * (12 * i + 6)
        if i % 6 != 2: put('boardwalk rail', p[0], p[1], t)


# --- the Pavilion of 1964, and the islands -----------------------------------------------------------------------------------
def pavilion():
    con, cap, steel, red, dark = tone('b9b0a0', 'stone'), tone('d9cba0', 'metal'), tone('e0cf9a', 'metal'), tone('b25a3a'), tone('4a4b4a'); cols = np.array([(8914.5, 1549), (8899, 1543), (8889, 1529), (8886, 1512.4), (8888.2, 1495.7), (8894.7, 1480.3), (8905, 1467), (8919.3, 1457.3), (8935.6, 1455), (8951, 1461.3), (8961, 1474.8), (8964, 1491.4), (8962, 1507.9), (8955.3, 1523.5), (8945.2, 1536.6), (8930.8, 1546.3)]); O = V(8925, 1502.4); c = cols - O
    def shell(level):
        s = Solid(); n = [12, 7, 5, 3][level]
        for x, y in c: s.turned([(1.75, 0), (1.75, 30.5)] if level else [(1.75, 0), (1.75, 28.6), (1.75, 30.5)], n, con, x=x, y=y, lids='b')
        # The crown: an outer and an inner ring of steel boxes with trusses between them.
        m = [64, 36, 20, 12][level]; a = np.arange(m) / m * 2 * pi; q = lambda k: (lambda e: np.c_[k[0] * cos(a), k[1] * sin(a)] @ np.array([[cos(e), sin(e)], [-sin(e), cos(e)]]))(np.radians(12.)) + (0, -.6); out, inn = q((34.6, 45.)), q((27.2, 37.4)); z0, z1 = 25.6, 29.4
        for p, w in ((out, 1.), (inn, .8)):
            i = lambda r, z: np.c_[p * (1 + r / 40), np.full(m, z)]; s.loft([i(w / 2, z0 if w > .9 else z0 + 1), i(w / 2, z1 if w > .9 else z1 - 1)], steel); s.loft([i(-w / 2, z1 if w > .9 else z1 - 1)[::-1], i(-w / 2, z0 if w > .9 else z0 + 1)[::-1]][::-1], steel); s.loft([i(w / 2, z1 if w > .9 else z1 - 1), i(-w / 2, z1 if w > .9 else z1 - 1)], cap); s.loft([i(-w / 2, z0 if w > .9 else z0 + 1), i(w / 2, z0 if w > .9 else z0 + 1)], dark)
        l = []; st = [1, 1, 1, 2][level]; k = [1, 1.3, 2, 3][level]
        for i in range(0, m, st): j = (i + st) % m; l.append(((*out[i], 28.9), (*inn[i], 27.8), .32 * k, steel)); l.append(((*inn[i], 27.8), (*out[j], 28.9), .26 * k, steel)); l.append(((*out[i], 26.2), (*inn[i], 27.0), .3 * k, steel)) if level < 2 else None
        if level == 0:
            for i in range(0, m, 8): l.append(((*inn[i], 27.2), (inn[i][0] * .12, inn[i][1] * .12, 24.2), .06, dark))
        return s.mesh(40) + bars(l, 4 if level == 0 else 3)
    part('pavilion', (shell(0), 330), (shell(1), 1900), (shell(3), 9000), step=(.03, .08, .2), shade=False); put('pavilion', *O, seed=NIGHT)
    T = [(0, 0, 69, 12.2, 3), (-9.2, 3.6, 56, 10., 2), (3.6, 10.4, 45, 9.4, 2)]   # three towers, the tallest first: place, height, radius of its platform
    def towers(level):
        s = Solid(); n = [28, 14, 9, 6][level]; l = []
        for x, y, h, r, _ in T:
            s.turned([(1.9, 0), (1.9, h - 6)], max(6, n // 2), con, x=x, y=y); s.turned([(2., h - 8), (3.4, h - 6.6), (r, h - 4.4), (r, h - 2.9), (r - .5, h - 2.9)] if level < 3 else [(2, h - 8), (r, h - 4), (r, h - 2.6)], n, con, x=x, y=y); s.turned([(r - .5, h - 3.1), (1.8, h - 3.)], n, dark, x=x, y=y) if level < 3 else None
            s.turned([(1.9, h - 3.2), (1.9, h - .4), (r * .82, h + .5), (r * .82, h + .9), (0, h + 1.)] if level < 2 else [(1.9, h - 3), (1.9, h - .4), (r * .8, h + .7), (0, h + .7)], n, lambda i, j: red if i > 3 or level > 1 and i > 2 else cap, x=x, y=y)
            if level < 2:
                for k in range(24 >> level): a = k / (24 >> level) * 2 * pi; l.append(((x + (r - .15) * cos(a), y + (r - .15) * sin(a), h - 3.2), (x + (r - .15) * cos(a), y + (r - .15) * sin(a), h - 1.8), .08 + .06 * level, steel)); l.append(((x + 1.6 * cos(a), y + 1.6 * sin(a), h - .3), (x + r * .8 * cos(a), y + r * .8 * sin(a), h + .45), .2, cap)) if level == 0 else None
                l += around(ring(r - .15, 24 >> level, h - 1.8, y, x), .10 + .08 * level, steel) + (around(ring(r - .15, 24, h - 2.4, y, x), .05, steel) if level == 0 else [])
        s.turned([(3.2, 0), (3.2, 5), (2.6, 5.4)], n, con); return s.mesh(40) + (bars(l, 3) if l else 0) if l else s.mesh(40)
    part('pavilion towers', (towers(0), 330), (towers(1), 1900), (towers(3), 12000), step=(.03, .08, .2), reach=6.); put('pavilion towers', 8880.5, 1549.5, seed=NIGHT)


def ellis():
    stone, brick, copper, dark, glass, steel, lamp = tone('d6cbb6', 'blocks'), tone('a5573f', 'blocks'), tone('7fb09b', 'stone'), tone('33393c', 'glass'), tone('9cc0b6', 'glass'), tone('3e5a52', 'metal'), tone('ffe2ac', 'lamp'); s = Solid(); w = 7.4
    s.block(w, w, 0, 27.5, brick)   # one of the four towers at the corners of the great hall
    for e in (-1, 1):
        for f in (-1, 1): s.block(1.2, 1.2, 0, 28.6, stone, x=e * (w / 2 - .3), y=f * (w / 2 - .3))
    s.moulded(w, w, [(.1, 26.6), (.75, 27.5), (.75, 28.1), (.2, 28.3), (.2, 29.3), (.1, 29.4)], stone)
    for k in range(4): q = Solid(); q.box(-1.3, 1.3, w / 2 - .1, w / 2 + .08, 17, 24, dark); q.box(-1.6, 1.6, w / 2, w / 2 + .3, 16.4, 17, stone); q.turned([(1.6, 0), (1.6, .3)], 10, stone, arc=180.); s.put(q, 0, 0, 0, 90 * k)
    s.turned([(3.0, 29.3), (3.0, 30.2), (2.7, 30.3), (2.7, 32.4), (3.2, 32.7), (3.2, 33.)], 16, stone); s.turned([(3.05, 33.), (3.0, 34.), (2.6, 35.3), (1.8, 36.5), (.9, 37.2), (.7, 37.3), (.65, 38.6), (.9, 38.7), (.5, 39.5), (.1, 39.9), (.05, 42.)], 16, copper)
    for k in range(8): a = (k + .5) / 8 * 2 * pi; q = Solid(); q.box(-.4, .4, 2.62, 2.76, 30.5, 32.1, dark); s.put(q, 0, 0, 0, np.degrees(a))
    for e in (-1, 1):
        for f in (-1, 1): s.turned([(.55, 28.3), (.55, 29.9), (.7, 30.), (.1, 31.6)], 8, copper, x=e * 3.1, y=f * 3.1)
    g = Solid(); g.block(w, w, 0, 28.2, brick); g.moulded(w, w, [(.6, 27.5), (.6, 28.2), (0, 29)], stone); g.turned([(2.9, 29), (3.1, 33), (2.6, 35.3), (.8, 37.4), (.1, 41)], 8, copper); h = Solid(); h.block(w, w, 0, 29, brick); h.turned([(3.2, 29), (2.8, 35), (.1, 41)], 4, copper)
    part('ellis tower', (s, 220), (g, 900), (h, 6000), step=.006)
    for x, y in ((-7594.2, -3428.6), (-7560.8, -3462.2), (-7565.8, -3399.5), (-7532, -3432.5)): put('ellis tower', x, y, 46.5, seed=NIGHT)
    s = Solid(); l = []; L = 29.   # the glass roof over the way from the ferry
    for i in range(8):
        y = -L / 2 + i * L / 7
        for x in (-4.4, 4.4): l.append(((x, y, 0), (x, y, 4.4), .22, steel))
        l += [((-6, y, 4.2), (0, y, 5.6), .2, steel), ((0, y, 5.6), (6, y, 4.2), .2, steel)]
    for x, z in ((-6, 4.2), (-3, 4.9), (0, 5.6), (3, 4.9), (6, 4.2)): l.append(((x, -L / 2, z), (x, L / 2, z), .12, steel))
    s.sheet([(-6, -L / 2, 4.28), (0, -L / 2, 5.68), (0, L / 2, 5.68), (-6, L / 2, 4.28)], glass); s.sheet([(0, -L / 2, 5.68), (6, -L / 2, 4.28), (6, L / 2, 4.28), (0, L / 2, 5.68)], glass); part('ellis canopy', (bars(l) + s.mesh(), 500), step=.004); put('ellis canopy', -7589.5, -3453, -42)


# --- the Statue of Liberty ---------------------------------------------------------------------------------------------------
def whole_(m):
    """Without the crumbs that thinning leaves."""
    import trimesh
    k = trimesh.graph.connected_component_labels(trimesh.Trimesh(m.v, m.f, process=False).face_adjacency, node_count=len(m.f)); f = m.f[np.bincount(k)[k] > 40]; u, i = np.unique(f, return_inverse=True); return Mesh(m.v[u], i.reshape(-1, 3), m.t[u], m.o[u])


def liberty():
    skin, gold, dark = tone('8db8a4', 'stone'), tone('ffc63a', 'gold'), tone('4c6a60', 'stone'); k = 33.6 / 1.8; c = Clay(skin); S = lambda p: tuple(np.asarray(p, float) * k); s = lambda v: np.asarray(v) * k
    # Lengths as for a person of 1.8 m. Her right arm (x > 0) holds the torch.
    c.ball(S((0, 0, 1.30)), s((.205, .150, .19)), s(.05)); c.limb([S((-.18, -.01, 1.425)), S((0, -.02, 1.47)), S((.185, -.01, 1.45))], s([.075, .085, .078]), s(.05)); c.limb([S((0, -.015, 1.46)), S((0, .004, 1.58))], s([.072, .050]), s(.03))
    stola = [(.0, .02, .03, .305, .250), (.10, .02, .025, .290, .240), (.40, .01, .015, .262, .215), (.75, .01, .0, .250, .195), (1.0, 0, 0, .228, .172), (1.18, 0, 0, .212, .158), (1.36, 0, 0, .205, .145)]; ring_ = lambda r: (r[0] * k, r[1] * k, r[2] * k, r[3] * k, r[4] * k); c.cloth([ring_(r) for r in stola], s(.03), folds=13, deep=.085, swing=.12, sway=.5)
    c.limb([S((.10, .04, .95)), S((.125, .200, .56)), S((.10, .10, .10))], s([.10, .085, .07]), s(.09))   # the bent knee under the cloth
    # The palla: a wrap from the right hip up over the left shoulder, in thick rolls, and what hangs from the left arm.
    fold = lambda pts, r, m=.010: c.limb(curve([S(p) for p in pts], s(.05), False), np.interp(np.linspace(0, 1, len(curve([S(p) for p in pts], s(.05), False))), np.linspace(0, 1, len(r)), s(r)), s(m))
    for i in range(6): u = i / 5; fold([(.225 - .01 * u, -.02, .70 + .24 * u), (.13, .185 - .01 * u, .76 + .26 * u), (-.04, .205 - .025 * u, .90 + .28 * u), (-.17, .125, 1.08 + .27 * u), (-.215, .0, 1.22 + .20 * u)], [.016, .022, .024, .022, .018])
    for i in range(5): u = i / 4; fold([(.225, -.03, .72 + .30 * u), (.10, -.185, .84 + .30 * u), (-.07, -.185, 1.0 + .28 * u), (-.19, -.08, 1.18 + .22 * u)], [.016, .022, .022, .018])
    c.cloth([ring_(r) for r in ((.52, 0, .01, .272, .224), (.72, .005, .005, .262, .212), (.95, 0, 0, .240, .186))], s(.02), folds=9, deep=.05, swing=.3, sway=-.8)
    for i in range(7): u = i / 6; fold([(-.225 - .075 * u, .10 - .19 * u, 1.12), (-.25 - .085 * u, .115 - .21 * u, .88), (-.262 - .075 * u, .12 - .22 * u, .52 + .10 * abs(u - .5))], [.022, .024, .018])
    fold([(-.19, -.02, 1.44), (-.235, .055, 1.36), (-.17, .135, 1.24), (-.03, .165, 1.16)], [.045, .042, .036, .026]); fold([(-.13, .06, 1.45), (-.05, .145, 1.33), (.09, .150, 1.22), (.19, .07, 1.16)], [.018, .022, .022, .018]); fold([(.13, .07, 1.44), (.06, .145, 1.34), (-.05, .160, 1.25)], [.018, .022, .020]); fold([(.03, .10, 1.45), (.01, .150, 1.36), (-.02, .165, 1.28)], [.016, .020, .018])
    # Left arm with the tablet leaning on it.
    c.limb([S((-.20, -.01, 1.42)), S((-.275, -.03, 1.17))], s([.080, .072]), s(.03)); c.limb([S((-.275, -.03, 1.17)), S((-.30, .20, 1.10))], s([.070, .044]), s(.03)); c.ball(S((-.312, .255, 1.115)), s((.034, .052, .030)), s(.02)); [c.limb([S((-.335 + .017 * i, .275, 1.085)), S((-.330 + .017 * i, .305, 1.125))], s(.0105), s(.008)) for i in range(4)]
    c.slab(S((-.330, .165, 1.235)), s((.020, .115, .200)), s(.008), s(.006), turn=(-14, -16, -32))
    # Right arm, the sleeve fallen back, and the torch.
    el, wr = V(.275, -.01, 1.72), V(.262, .035, 2.02); c.limb([S((.19, -.01, 1.43)), S((.245, -.015, 1.58)), S(el)], s([.085, .078, .058]), s(.045)); c.limb([S(el), S(el * .5 + wr * .5 + V(.006, 0, 0)), S(wr)], s([.057, .055, .040]), s(.03)); c.ball(S(wr + V(0, .012, .045)), s((.040, .045, .050)), s(.02)); [fold([(.13 + .02 * i, .065 - .03 * i, 1.38), (.205 + .015 * i, .055 - .035 * i, 1.50), (.262 + .005 * i, .03 - .03 * i, 1.60 + .015 * i)], [.018, .022, .012]) for i in range(4)]; c.ball(S((.262, -.012, 1.615)), s((.066, .062, .026)), s(.02))
    t = wr + V(-.002, .015, .05); c.limb([S(t - V(0, 0, .10)), S(t + V(0, 0, .06)), S(t + V(0, 0, .15))], s([.012, .022, .040]), s(.008)); [c.ball(S(t + V(0, 0, z)), s((r, r, h)), s(.006)) for z, r, h in ((.165, .088, .010), (.205, .090, .007), (.185, .045, .03))]; c.ball(S(t + V(0, 0, -.10)), s(.022), s(.006))
    # Head: a full classical face, waved hair tied behind, and the crown.
    whole, c = c, Clay(skin); c.limb([S((0, .0, 1.50)), S((0, .004, 1.60))], s([.066, .062]), s(.02)); F = lambda x, y, z: S((x, y + .012, z + 1.695)); c.ball(F(0, -.008, .02), s((.080, .098, .104)), s(.02)); c.ball(F(0, .022, -.045), s((.063, .068, .072)), s(.03)); c.limb([F(0, .090, .035), F(0, .113, -.016)], s([.0085, .0125]), s(.012)); c.limb([F(-.040, .078, .036), F(-.014, .092, .034)], s(.0105), s(.012)); c.limb([F(.040, .078, .036), F(.014, .092, .034)], s(.0105), s(.012)); c.limb([F(-.020, .083, -.047), F(0, .097, -.046), F(.020, .083, -.047)], s([.006, .009, .006]), s(.006)); c.limb([F(-.015, .083, -.063), F(0, .092, -.063), F(.015, .083, -.063)], s([.006, .009, .006]), s(.006)); c.ball(F(0, .078, -.092), s((.024, .022, .020)), s(.02))
    for e in (-1, 1):
        c.ball(F(e * .030, .094, .014), s((.017, .013, .010)), s(.010), cut=True); c.ball(F(e * .030, .080, .013), s((.013, .010, .008)), s(.004))
        for i in range(4): c.limb([F(e * .012, .085 - .012 * i, .088 + .008 * i), F(e * .055, .060 - .014 * i, .070 + .011 * i), F(e * .084, .01 - .016 * i, .030 + .012 * i), F(e * .070, -.070, -.012 + .014 * i)], s([.013, .017, .017, .015]), s(.010))
        c.limb([F(e * .05, -.085, -.02), F(e * .062, -.045, -.10), F(e * .070, .0, -.19)], s([.018, .016, .010]), s(.015))
    c.ball(F(0, -.112, -.005), s((.046, .038, .042)), s(.02))
    head, c = c, whole; c.ball(F(-.105, .09, -1.70), s((.050, .105, .038)), s(.02)); c.ball(F(.125, .02, -1.68), s((.048, .10, .045)), s(.02))
    m = [whole_(a) + whole_(b) for a, b in list(zip(smooth(c, .15, 5600, 1100, reach=7.), smooth(head, .06, 2300, 330, reach=2.))) + [(smooth(c, 0.5, 380, reach=7.)[0], smooth(head, .25, 110, reach=2.)[0])]]
    far = Solid(); far.loft([[(x + a * cos(g), y + b * sin(g), z) for g in np.arange(6) / 6 * 2 * pi] for z, x, y, a, b in ((0, .4, .4, 5.7, 4.7), (15, 0, 0, 5, 4), (25.5, 0, 0, 3.9, 2.9), (27.6, 0, 0, 1.6, 1.6), (31, 0, .2, 1.9, 2.1), (34, 0, .2, 2, 2.2))], skin, 'b')
    far.loft([[(x + a * cos(g), y + a * sin(g), z) for g in np.arange(4) / 4 * 2 * pi] for z, x, y, a in ((25, 3.2, 0, 1.7), (32, 5.1, -.2, 1.3), (38.6, 4.9, .8, .9), (42, 4.9, .9, 1.7))], skin, 'b'); far.box(-6.6, -3.6, .5, 5.2, 19, 27, skin, ''); far.turned([(1.6, 33), (4.6, 36.2), (1.4, 34.8)], 7, skin); m.append(far.mesh())
    def rest(level):
        q = Solid(); n = [8, 5, 3, 3][level]; w = [1, 1.15, 1.8, 3][level]
        for i in range(7):
            a = np.radians((i - 3) * 25.); u = V(np.sin(a) * cos(.42), np.cos(a) * cos(.42), sin(.42)); o = V(0, .010, 1.79) * k; b, e = o + u * .092 * k, o + u * (.112 * k + 3.4)
            if level < 3: q.pipe([b, b * .4 + e * .6, e], [.17 * w, .17 * w, .05 * w], max(3, n // 2 + 1), skin, 'b')
        if level < 3:   # the diadem with its row of windows
            m = [26, 13, 8][level]; o = lambda e, z: [((.100 * e) * k * sin(g), (.010 + .114 * e * cos(g)) * k, (1.695 + z) * k) for g in -np.arange(m) / m * 2 * pi]; q.loft([o(.96, .060), o(1.04, .064), o(1.04, .072), o(1.0, .074), o(1.03, .104), o(1.10, .108), o(1.12, .118), o(.98, .122), o(.5, .135)] if level < 2 else [o(1, .06), o(1.1, .115), o(.5, .13)], skin, 'b')
            if level < 2:
                for i in np.arange(-8, 9, 1 + level): g = i * .165; h = Solid(); w_ = .0055 * k * (1 + .7 * level); h.box(-w_, w_, 0, .16, 0, .021 * k, dark, 'd'); q.put(h, 1.005 * .100 * k * sin(g), (.010 + 1.005 * .114 * cos(g)) * k - .05, (1.695 + .0785) * k, -np.degrees(np.arctan2(sin(g) * .114, cos(g) * .100)))
        f = t * k + V(0, 0, .19 * k)
        if level < 2:   # the balcony round the flame, and the flame in gold
            for i in range(16 >> level): a = i / (16 >> level) * 2 * pi; q.beam(f + V(1.5 * cos(a), 1.5 * sin(a), -.35), f + V(1.5 * cos(a), 1.5 * sin(a), .75), .07 * w, skin)
            q.turned([(1.46, f[2] + .7), (1.56, f[2] + .7), (1.56, f[2] + .84), (1.46, f[2] + .84)], 16 >> level, skin, x=f[0], y=f[1])
        tw = lambda r, z, a: [f + V(r * (1 + .22 * sin(3 * g + a)) * cos(g + a) + dx(z), r * (1 + .22 * sin(3 * g + a)) * sin(g + a), z) for g in np.arange(n * (2 if level == 0 else 1)) / (n * (2 if level == 0 else 1)) * 2 * pi]; dx = lambda z: .22 * sin(z * 1.1)
        q.loft([tw(r * w ** .5, z, a) for r, z, a in ((.55, .2, 0), (.98, .9, .2), (1.08, 1.7, .5), (.86, 2.6, .8), (.48, 3.5, 1.1), (.10, 4.5, 1.4))], gold, 'b'); return q.mesh(50)
    part('liberty', *[(m[i] + rest(i), far) for i, far in enumerate((260, 900, 4000, 18000))], shade=False, step=(.034, .068, .14, .3))
    d = json.load(open(os.path.join(HERE, '..', 'icons', 'drawn.json')))['Statue of Liberty']; put('liberty', d['x'] / 10 + 4.1, d['y'] / 10 - .65, 212.7, 47., seed=NIGHT)


def build():
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
    for f in (liberty, unisphere, wonder_wheel, cyclone, thunderbolt, eagle, parachute, small_rides, build_rail, pavilion, ellis):
        if not only or f.__name__ in only: f()
