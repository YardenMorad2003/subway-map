"""Tools for drawing famous buildings one by one: flat faces, each with a style of wall from a table.

A style is a row of 24 numbers, read by site/js/icons.js:
  bay, floor (m)      kind: 0 upright strips of windows, 1 level bands, 2 a net of triangles, 3 no windows      kind 0, 1: a thicker pier every so many bays; 2: height of a floor (m)
  left, right, bottom, top of the window as a share of bay and floor
  wall: red, green, blue, shine      what is between windows: red, green, blue, and how thick the thicker pier or the net is, as a share      glass: red, green, blue, shine
  how much panes differ      how deep they lie back (m)      height at which the floors start (m)      light on the wall at night
A building stands on map metres (x east, y north). Faces are lists of (x, y, z) in metres from its middle.
"""
import json

import numpy as np
import shapely

from fold import folded

STYLES, NAMES = [[1, 1, 3, 0] + [0] * 20], {}
ALIKE = [.4, .2, 1e-9, 1e-9, *[.06] * 4, *[.028] * 3, .15, *[.045] * 3, .06, *[.025] * 3, .3, .5, .3, .3, .06]   # styles closer than this look the same, number by number (see kit.py)


def shared(c, steps=20):
    """A colour near this one that many walls can share: brightness goes in steps, and so does the tint, but finely and apart from it, or grey walls would turn pink."""
    c = np.maximum(np.asarray(c, float), .002); g = (round(float(c @ (.3, .6, .1)) ** (1 / 2.2) * steps) / steps) ** 2.2; t = np.round(c / c[1] / .05) * .05; return [round(float(v), 4) for v in t * max(g, .002) / (t @ (.3, .6, .1))]


def rgb(v): return [round((int(v[i:i + 2], 16) / 255) ** 2.2, 4) for i in (0, 2, 4)]


def style(name, wall, glass='20262c', sill=None, bay=1.5, floor=3.9, kind='strips', x=(.2, .8), y=(.25, .95), every=0, thick=0., shine=.0, gloss=.7, vary=.5, deep=0., start=0., night=0.):
    """Adds a style and returns its name. Colours are what a camera sees in daylight."""
    NAMES[name] = len(STYLES)
    STYLES.append([bay, floor, dict(strips=0, bands=1, net=2, solid=3)[kind], every, *x, *y, *rgb(wall), shine, *rgb(sill or wall), thick, *rgb(glass), gloss, vary, deep, start, night]); assert len(STYLES) < 65536; return name   # before equal rows are merged; build.py checks the rows that are left


def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049   # latitude and longitude to map metres


def ccw(p): p = np.asarray(p, float)[:, :2]; a, b = p.T; return p if np.sum(a * np.roll(b, -1) - np.roll(a, -1) * b) > 0 else p[::-1]


class Building:
    """Give the middle as map metres, or as latitude and longitude with at=True. `turn` is how far the building's own x axis points north of east, in degrees; Manhattan's streets have 29 (-29 going east)."""
    def __init__(self, name, x, y, turn=0., instead=(), latlon=False):
        if latlon: x, y = (y + 73.95) * 84478, (x - 40.73) * 111049
        self.name, self.x, self.y, self.instead, self.faces = name, round(x, 1), round(y, 1), instead, []; a = np.radians(turn); self.R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])

    def face(self, points, look):
        p = np.asarray(points, float); keep = np.abs(p - np.roll(p, 1, 0)).max(1) > .02; p = p[keep]
        if len(p) > 2: self.faces.append((0 if look is None else NAMES[look], np.c_[p[:, :2] @ self.R, p[:, 2]]))

    def flat(self, outline, z, look=None, holes=()):
        """A level face. look None shows the photo from above."""
        if not len(holes): return self.face(np.c_[ccw(outline), np.full(len(outline), z)], look)
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.Polygon(outline, holes))): self.face(np.c_[np.array(t.exterior.coords)[:3], [z] * 3], look)

    def wall(self, a, b, low, high, look): self.face([(*a, low), (*b, low), (*b, high), (*a, high)], look)

    def prism(self, outline, low, high, look, roof=None, floor=False):
        """Upright walls on an outline and a flat roof. `look` may be a list, one per edge, or a function of the edge's outward direction in degrees (0 east, 90 north). roof False leaves it open."""
        p = ccw(outline)
        for i, (a, b) in enumerate(zip(p, np.roll(p, -1, 0))): self.wall(a, b, low, high, self.pick(look, i, a, b))
        if roof is not False: self.flat(p, high, roof)
        if floor: self.flat(p, low, floor)

    @staticmethod
    def pick(look, i, a, b): return look[i % len(look)] if isinstance(look, (list, tuple)) else look(np.degrees(np.arctan2(a[0] - b[0], b[1] - a[1])) % 360) if callable(look) else look

    def loft(self, rings, look, roof=False):
        """Walls through outlines at rising heights: [(z, outline), ...], all with the same number of corners in the same order."""
        rings = [(z, np.asarray(p, float)[:, :2]) for z, p in rings]
        for (z0, p), (z1, q) in zip(rings, rings[1:]):
            for i in range(len(p)):
                j = (i + 1) % len(p); u = self.pick(look, i, p[i], p[j] if np.hypot(*(p[j] - p[i])) > .01 else q[j]); f = [(*p[i], z0), (*p[j], z0), (*q[j], z1), (*q[i], z1)]
                n = np.cross(np.subtract(f[1], f[0]), np.subtract(f[3], f[0])); flat = np.linalg.norm(n) < 1e-6 or abs(np.dot(n / np.linalg.norm(n), np.subtract(f[2], f[0]))) < .04
                if flat: self.face(f, u)
                else: self.face(f[:3], u); self.face([f[0], f[2], f[3]], u)
        if roof is not False: self.flat(rings[-1][1], rings[-1][0], roof)

    def box(self, x, y, w, d, low, high, look, roof=None, turn=0.): self.prism(rect(x, y, w, d, turn), low, high, look, roof)

    def beam(self, a, b, w, look, up=(0, 0, 1)):
        """A square bar from a to b, w metres thick (or (across, along `up`))."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); s = np.cross(d, up); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-6 else np.array([1., 0, 0]); u = np.cross(s, d); w = np.broadcast_to(w, 2) / 2; c = [s * w[0] + u * w[1], -s * w[0] + u * w[1], -s * w[0] - u * w[1], s * w[0] - u * w[1]]
        for i in range(4): self.face([a + c[i], a + c[(i + 1) % 4], b + c[(i + 1) % 4], b + c[i]], look)
        self.face([b + v for v in c], look); self.face([a + v for v in c], look)


def rect(x, y, w, d, turn=0.):
    """Corners of a rectangle around (x, y), starting south-west."""
    a = np.radians(turn); c, s = np.cos(a), np.sin(a); return np.array([(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))])


def circle(x, y, r, n=32, start=0., ry=None): a = np.radians(start) + np.arange(n) / n * 2 * np.pi; return np.c_[x + r * np.cos(a), y + (ry or r) * np.sin(a)]


def notched(w, d, cx, cy=None):
    """A rectangle with its corners cut out in steps of cx by cy."""
    cy = cx if cy is None else cy; a, b = w / 2, d / 2; return np.array([(-a + cx, -b), (a - cx, -b), (a - cx, -b + cy), (a, -b + cy), (a, b - cy), (a - cx, b - cy), (a - cx, b), (-a + cx, b), (-a + cx, b - cy), (-a, b - cy), (-a, -b + cy), (-a + cx, -b + cy)])


def bevelled(w, d, c, e=None): e = c if e is None else e; a, b = w / 2, d / 2; return np.array([(-a + c, -b), (a - c, -b), (a, -b + e), (a, b - e), (a - c, b), (-a + c, b), (-a, b - e), (-a, -b + e)])


def save(buildings, path, **more):
    """Styles that no wall uses are left out. The table is a texture with a row for each; site/js/icons.js stands them in columns of 4,096, which every graphics card takes, and the room is 16,384 rows."""
    used = sorted({0} | {int(s) for b in buildings for s, _ in b.faces}); assert len(used) <= 16384, f'{len(used)} wall patterns, room for 16,384'; row = {s: i for i, s in enumerate(used)}; out, rows = [], []
    if 'base' in more: base = more['base']; more['base'] = {**base, 'first': sum(s < base['first'] for s in used), 'kinds': ''.join(base['kinds'][s - base['first']] for s in used if base['first'] <= s < base['first'] + len(base['kinds']))}   # rims.py adds its own after those
    for b in buildings:
        top = max(p[:, 2].max() for _, p in b.faces); rows.append([b.name, b.x, b.y, round(float(top), 1), len(b.faces)])
        for s, p in b.faces: out.append(np.r_[row[int(s)], len(p), np.round(p * 20).astype(int).ravel()])
    v = np.concatenate(out); assert np.abs(v).max() < 32768; z = folded(v, rows)
    json.dump(dict(**more, styles=[STYLES[s] for s in used], list=rows, faces=z), open(path, 'w'), separators=(',', ':')); print(len(rows), 'buildings,', len(used) - 1, 'styles,', len(out), 'faces,', round(len(z) / 1000), 'KB')


class Model:
    """The city's 3-D Building Model of 2014, by building number (BIN). Needs $PHOTO_WORK/shapes from tools/shapes."""
    held = None

    @classmethod
    def read(cls, bin_):
        """Its flat faces, corner by corner, in map metres; its outline on the ground today; and the middle of that."""
        import os
        import pickle
        import sys
        if os.environ.get('TALL'):   # a small file with the 8,000 tall buildings alone: {BIN: corners from the middle, corners of each face, outline, middle}
            if not cls.held: cls.held = pickle.load(open(os.environ['TALL'], 'rb'))
            if str(bin_) in cls.held: xyz, n, g, c = cls.held[str(bin_)]; return [p + (*c, 0) for p in np.split(xyz.astype(float), np.cumsum(n)[:-1])] if len(n) else [], shapely.from_wkb(g), c
            raise KeyError(f'{bin_} is not in $TALL')
        import pandas as pd
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shapes')); import model
        if not cls.held: f = pd.read_pickle(f'{model.RAW}/foot.pkl'); cls.held = f, dict(np.load(f'{model.W}/match.npz')), {}, {b: i for i, b in enumerate(f.bin.values)}
        f, m, areas, by = cls.held; i = by[str(bin_)]; g = shapely.from_wkb(f.g.values[i]); a, n = int(m['da'][i]), int(m['n'][i]); faces = []
        if a:
            if a not in areas: areas[a] = model.load(a)
            d = areas[a]
            for k in range(d['bld'][n], d['bld'][n + 1]):
                r = [d['xyz'][d['ring'][j]:d['ring'][j + 1]] - (0, 0, m['base'][i]) for j in range(k, k + 1)][0]; faces.append(r[:-1] if np.allclose(r[0], r[-1]) else r)
        return faces, g, np.array(shapely.minimum_rotated_rectangle(g).centroid.coords[0])


def modelled(name, bin_, look, turn=-29.24, least=0., cuts=()):
    """A building with the city's own shape. look(z, n, c, low, high, area) names the style of a face from its middle's height, its outward direction and its middle in the building's own axes, and its lowest and highest corner; False leaves it out."""
    faces, _, c = Model.read(bin_); return dressed(name, faces, c, look, turn, least, cuts)


def merged(triangles):
    """Joins triangles that lie in one plane into larger faces."""
    planes = {}
    for t in triangles:
        n = np.cross(t[1] - t[0], t[2] - t[0]); a = np.linalg.norm(n)
        if a < 1e-3: continue
        n /= a; key = (*np.round(n, 2) + 0., round(float(n @ t[0]) / .4)); planes.setdefault(key, []).append((n, t))
    out = []
    for l in planes.values():
        n, o = l[0][0], l[0][1][0]; u = np.cross((0, 0, 1), n) if abs(n[2]) < .99 else np.array([1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
        flat = shapely.union_all(shapely.polygons([np.c_[(t - o) @ u, (t - o) @ v] for _, t in l]), grid_size=.01)
        for q in shapely.get_parts(flat):
            if q.geom_type != 'Polygon': continue
            for r in ([q] if not q.interiors else shapely.get_parts(shapely.constrained_delaunay_triangles(q))): c = np.array(r.exterior.coords)[:-1]; out.append(o + np.outer(c[:, 0], u) + np.outer(c[:, 1], v))
    return out


def sliced(p, z):
    """A face cut at a height: the part below and the part above."""
    out = []
    for up in (-1, 1):
        l = []
        for a, b in zip(p, np.roll(p, -1, 0)):
            if (a[2] - z) * up >= 0: l.append(a)
            if (a[2] - z) * (b[2] - z) < 0: l.append(a + (b - a) * (z - a[2]) / (b[2] - a[2]))
        if len(l) > 2: out.append(np.array(l))
    return out


def dressed(name, faces, middle, look, turn=-29.24, least=0., cuts=()):
    """A building from faces in map metres. look() is as for modelled(); faces are first cut at the heights in `cuts`."""
    b = Building(name, *middle, turn); inv = b.R.T
    for z in cuts: faces = [q for p in faces for q in (sliced(p, z) if p[:, 2].min() < z - .05 and p[:, 2].max() > z + .05 else [p])]
    for p in faces:
        q = np.c_[(p[:, :2] - (b.x, b.y)) @ inv, p[:, 2]]; r = np.roll(q, -1, 0); n = np.cross(q - q[0], r - q[0]).sum(0) / 2; area = np.linalg.norm(n)
        if area < max(least, .05) or q[:, 2].max() < .3: continue
        s = look(q[:, 2].mean(), n / area, q.mean(0), q[:, 2].min(), q[:, 2].max(), area)
        if s is not False: b.face(q, s)
    return b


def plain(*tiers, roof=None, steep=.6, slope=None):
    """The usual look(): a style for each tier, given as (up to this height, style), or one style; `slope` for faces between upright and level, `roof` for level ones."""
    def look(z, n, c, low, high, area):
        if abs(n[2]) > (.95 if slope else steep): return roof
        if abs(n[2]) > .12 and slope: return slope
        return next((s for top, s in tiers if z <= top), tiers[-1][1]) if isinstance(tiers[0], tuple) else tiers[0]
    return look


def drawn(name, look, turn=-29.24, cuts=(), title=None):
    """A tower newer than the city's model, in the shape volunteers drew for OpenStreetMap (drawn.json). look() as for modelled()."""
    import os
    m = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drawn.json')))[name]; v = np.reshape(m['v'], (-1, 3)) / 10 + (m['x'] / 10, m['y'] / 10, 0); return dressed(title or name, merged(v[np.reshape(m['i'], (-1, 3))]), (m['x'] / 10, m['y'] / 10), look, turn, cuts=cuts)
