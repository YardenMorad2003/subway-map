"""Tools for building statues, monuments, rides and other famous things as small meshes. site/js/places.js draws them.

Metres: y points to where the thing faces, x to its own right, z up, the ground at 0. Two ways to build:
  Solid    flat faces, boxes, turned and bent shapes, pipes; edges sharper than `soft` degrees stay sharp
  clay     smooth bodies out of distance functions (clay.py), melted together: people, horses, birds
Every part is a list of versions from detailed to plain, each with the distance up to which it is used. The dark in corners (how much of the sky a corner sees) is worked out here, once, and kept with each corner.
A tone is a colour and what the thing is made of, see MADE; places.js has a line of shader code for each.
"""
import base64
import json
import zlib

import numpy as np

MADE = dict(matt=0, stone=1, bronze=2, gold=3, metal=4, water=5, spray=6, redglass=7, lamp=8, flag=9, leaf=10, rock=11, wood=12, glass=13, neon=14, blocks=15, sign=16, seats=17, ribs=18, lawn=19, lit=20)
TONES, _index = [], {}
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def tone(colour, made='matt'):
    """The number of a colour (hex, as a camera sees it in daylight) with what it is made of."""
    k = (colour, MADE[made])
    if k not in _index: _index[k] = len(TONES); TONES.append([colour, MADE[made]]); assert len(TONES) < 256
    return _index[k]


class Mesh:
    """Corners v (n, 3), triangles f (m, 3), a tone for each corner t (n), and how open to the sky each is o (n), 0 to 1."""
    def __init__(self, v, f, t, o=None): self.v, self.f, self.t = np.asarray(v, float), np.asarray(f, int), np.broadcast_to(np.asarray(t, int), len(v)).copy(); self.o = np.ones(len(v)) if o is None else o

    def moved(self, x=0, y=0, z=0, turn=0., scale=1.):
        """`turn` in degrees against the clock seen from above."""
        a = np.radians(turn); c, s = np.cos(a), np.sin(a); v = self.v * scale; return Mesh(np.c_[v[:, 0] * c - v[:, 1] * s + x, v[:, 0] * s + v[:, 1] * c + y, v[:, 2] + z], self.f, self.t, self.o)

    def __add__(self, b): return Mesh(np.r_[self.v, b.v], np.r_[self.f, b.f + len(self.v)], np.r_[self.t, b.t], np.r_[self.o, b.o])
    __radd__ = lambda self, b: self if b == 0 else b + self


class Solid:
    def __init__(self): self.l = []   # (corners of a flat face, tone)
    def face(self, p, t):
        """Corners against the clock seen from outside."""
        self.l.append((np.asarray(p, float), t))
    def sheet(self, p, t): self.face(p, t); self.face(list(p)[::-1], t)

    def box(self, x, X, y, Y, z, Z, t, skip=''):
        """`skip` names sides left out: l r (left, right) b f (back, front) d u (down, up)."""
        for k, p in dict(l=[(x, Y, z), (x, y, z), (x, y, Z), (x, Y, Z)], r=[(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], b=[(x, y, z), (X, y, z), (X, y, Z), (x, y, Z)], f=[(X, Y, z), (x, Y, z), (x, Y, Z), (X, Y, Z)], d=[(x, Y, z), (X, Y, z), (X, y, z), (x, y, z)], u=[(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)]).items():
            if k not in skip: self.face(p, t)

    def block(self, w, d, z, Z, t, x=0, y=0, skip='d', ledge=0., step=.0):
        """A box around (x, y); with `ledge`, its upper edge is cut off at 45 degrees by that much."""
        if not ledge: return self.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, Z, t, skip)
        r = lambda e, h: [(x - w / 2 + e, y - d / 2 + e, h), (x + w / 2 - e, y - d / 2 + e, h), (x + w / 2 - e, y + d / 2 - e, h), (x - w / 2 + e, y + d / 2 - e, h)]; self.loft([r(0, z), r(0, Z - ledge), r(ledge, Z)], t, 'b')

    def moulded(self, w, d, line, t, x=0, y=0, lid=True):
        """A block whose sides follow `line`: [(how far out from w x d, height), ...] going up. For plinths, cornices and caps."""
        self.loft([[(x - w / 2 - e, y - d / 2 - e, h), (x + w / 2 + e, y - d / 2 - e, h), (x + w / 2 + e, y + d / 2 + e, h), (x - w / 2 - e, y + d / 2 + e, h)] for e, h in line], t, 'b' if lid else '')

    def loft(self, rings, t, lids='', open_=False):
        """A skin over rings with equally many points, each ring against the clock seen from above, going up. `t` may be a function of (ring, corner)."""
        rings = [np.asarray(r, float) for r in rings]; n = len(rings[0]); T = t if callable(t) else lambda i, j: t
        for i in range(1, len(rings)):
            a, b = rings[i - 1], rings[i]
            for j in range(n - open_):
                k = (j + 1) % n; p = [a[j], a[k], b[k], b[j]]; self.l.append((np.array(p), T(i, j)))
        if 'a' in lids: self.face(rings[0][::-1], T(0, 0))
        if 'b' in lids: self.face(rings[-1], T(len(rings), 0))

    def turned(self, line, n, t, x=0, y=0, lids='', start=0., arc=360.):
        """A round shape from [(radius, height), ...] going up."""
        whole = arc >= 360; a = np.radians(start + np.arange(n if whole else n + 1) / n * arc); self.loft([np.c_[x + r * np.cos(a), y + r * np.sin(a), np.full(len(a), h)] for r, h in line], t, lids, not whole)

    def pipe(self, path, r, n, t, lids='', closed=False):
        """A round bar along a path; r is one radius or one for each point."""
        p = np.asarray(path, float); m = len(p); r = np.broadcast_to(r, m); s = None; rings = []
        for i in range(m):
            d = unit(p[(i + 1) % m if closed else min(i + 1, m - 1)] - p[(i - 1) % m if closed else max(i - 1, 0)]); s = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (0, 1, 0)) if s is None else s - d * (s @ d); s = unit(s); u = np.cross(s, d); a = (np.arange(n) + .5) / n * 2 * np.pi; rings.append(p[i] + r[i] * (np.outer(np.cos(a), s) + np.outer(np.sin(a), -u)))
        self.loft(rings + rings[:1] if closed else rings, t, '' if closed else lids)

    def beam(self, a, b, w, t, h=None, lids=False, up=(0, 0, 1)):
        """A square bar from a to b, w wide and h high."""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); s = np.cross(d, up); s = unit(s) if np.linalg.norm(s) > 1e-6 else np.array([1., 0, 0]); u = np.cross(s, d); h = h or w; c = [s * w / 2 - u * h / 2, s * w / 2 + u * h / 2, -s * w / 2 + u * h / 2, -s * w / 2 - u * h / 2]
        for i in range(4): self.face([a + c[i], a + c[(i + 1) % 4], b + c[(i + 1) % 4], b + c[i]][::-1], t)
        if lids: self.face([a + v for v in c], t); self.face([b + v for v in c][::-1], t)

    def put(self, other, x=0, y=0, z=0, turn=0., scale=1., mirror=False):
        a = np.radians(turn); c, s = np.cos(a), np.sin(a)
        for p, t in other.l:
            p = p * scale
            if mirror: p = (p * (-1, 1, 1))[::-1]
            self.l.append((np.c_[p[:, 0] * c - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * c + y, p[:, 2] + z], t))

    def mesh(self, soft=35.):
        import mapbox_earcut as ear
        P, T = [], []
        for p, t in self.l:
            n = np.cross(p, np.roll(p, -1, 0)).sum(0); a = np.linalg.norm(n)
            if a < 1e-9: continue
            if len(p) == 3: tri = [(0, 1, 2)]
            elif len(p) == 4 and min(np.cross(p[(i + 1) % 4] - p[i], p[(i + 2) % 4] - p[(i + 1) % 4]) @ n for i in range(4)) >= 0: tri = [(0, 1, 2), (0, 2, 3)]
            else:
                n = n / a; u = unit(np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))); w = np.cross(n, u); q = np.c_[p @ u, p @ w]; tri = ear.triangulate_float64(q, np.array([len(q)], np.uint32)).reshape(-1, 3)
                tri = [f if np.cross(p[f[1]] - p[f[0]], p[f[2]] - p[f[0]]) @ n > 0 else f[::-1] for f in tri]
            for f in tri: P.append(p[list(f)]); T.append(t)
        P, T = np.array(P), np.array(T); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(n, axis=1); ok = a > 1e-9; P, T, n = P[ok], T[ok], unit(n[ok]); m = len(P)
        key = np.round(P.reshape(-1, 3) * 1000).astype(np.int64); _, at = np.unique(key, axis=0, return_inverse=True); at = at.ravel(); order = np.argsort(at, kind='stable'); starts = np.flatnonzero(np.r_[True, np.diff(at[order]) > 0, True]); group = np.empty(m * 3, int); G = 0; limit = np.cos(np.radians(soft))
        for i in range(len(starts) - 1):   # corners at one place share a normal if their faces can be reached from each other over soft edges
            l = order[starts[i]:starts[i + 1]]; N = n[l // 3]; tt = T[l // 3]; link = (N @ N.T > limit) & (tt[:, None] == tt); left = np.ones(len(l), bool)
            while left.any():
                s = np.zeros(len(l), bool); s[np.flatnonzero(left)[0]] = True
                while True:
                    e = link[s].any(0) & left | s
                    if (e == s).all(): break
                    s = e
                group[l[s]] = G; G += 1; left &= ~s
        first = np.empty(G, int); first[group[::-1]] = np.arange(m * 3)[::-1]; return Mesh(P.reshape(-1, 3)[first], group.reshape(-1, 3), T[first // 3])


def normals(m):
    n = np.zeros_like(m.v); c = np.cross(m.v[m.f[:, 1]] - m.v[m.f[:, 0]], m.v[m.f[:, 2]] - m.v[m.f[:, 0]])
    for i in range(3): np.add.at(n, m.f[:, i], c)
    return unit(n)


def shaded(m, reach=None, rays=64, ground=True, also=None):
    """Works out how open each corner is, by looking around from it. `also` is a mesh that only casts shade."""
    import trimesh
    size = np.ptp(m.v, 0).max(); reach = reach or min(4., size * .5); n = normals(m); all_ = m + also if also else m; T = trimesh.Trimesh(all_.v, all_.f, process=False); I = trimesh.ray.ray_pyembree.RayMeshIntersector(T)
    i = np.arange(rays) + .5; r, a = np.sqrt(i / rays), i * 2.399963; h = np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)]; s = unit(np.cross(n, np.where(np.abs(n[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); u = np.cross(n, s); d = h[None, :, 0, None] * s[:, None] + h[None, :, 1, None] * u[:, None] + h[None, :, 2, None] * n[:, None]
    # start a little inside the faces around the corner, so that a corner on an edge is not judged by its own faces
    mid = np.zeros_like(m.v); cnt = np.zeros(len(m.v)); c = m.v[m.f].mean(1)
    for k in range(3): np.add.at(mid, m.f[:, k], c); np.add.at(cnt, m.f[:, k], 1)
    p = m.v + (mid / np.maximum(cnt, 1)[:, None] - m.v) * .06 + n * size * 2e-4 + n * .004; o = np.repeat(p, rays, 0); d = d.reshape(-1, 3); far = np.full(len(o), 1e9); hit, ray, _ = I.intersects_location(o, d, multiple_hits=False)
    if len(ray): far[ray] = np.linalg.norm(hit - o[ray], axis=1)
    open_ = np.clip(far / reach, 0, 1) ** .7
    if ground: g = np.where(d[:, 2] < -1e-6, -o[:, 2] / np.minimum(d[:, 2], -1e-6), 1e9); open_ = np.minimum(open_, .45 + .55 * np.clip(g / (reach * 1.5), 0, 1))
    return Mesh(m.v, m.f, m.t, open_.reshape(-1, rays).mean(1))


def fewer(m, faces):
    """A plainer version of a smooth mesh."""
    import fast_simplification as fs
    if len(m.f) <= faces: return m
    v, f = fs.simplify(m.v.astype(np.float32), m.f.astype(np.int32), 1 - faces / len(m.f), agg=5); from scipy.spatial import cKDTree
    k = cKDTree(m.v).query(v)[1]; return Mesh(v, f, m.t[k], m.o[k])


PARTS, PUT, SCREENS = [], [], []
def part(name, *versions, soft=35., shade=True, reach=None, ground=True, step=0.):
    """Adds a part. `step`: corners are rounded to so many metres (one number, or one for each version), which saves space in large thin things. Each version is (mesh or Solid, metres from the camera up to which it is used); the last distance is where it vanishes."""
    out = []
    for m, far in versions:
        if isinstance(m, Solid): m = m.mesh(soft)
        m = shaded(m, reach, ground=ground) if shade else m; m.step = step if np.isscalar(step) else step[min(len(out), len(step) - 1)]; out.append((m, far))
    PARTS.append((name, out)); print(f'{name:28}', ' '.join(f'{len(m.f)}@{far:.0f}' for m, far in out)); return name


def put(name, x, y, turn=0., z=0., scale=1., seed=0):
    """Stands a part on the map: x and y in map metres, `turn` in degrees: 0 faces north, 90 west, 180 south."""
    PUT.append((name, x, y, z, turn, scale, seed))
def place(lat, lon): return (lon + 73.95) * 84478, (lat - 40.73) * 111049


def packed(m):
    """A mesh in few bytes: corners in the order triangles meet them, as steps from one to the next."""
    f = m.f.copy(); _, first = np.unique(f.ravel(), return_index=True); order = f.ravel()[np.sort(first)]; new = np.empty(len(m.v), int); new[order] = np.arange(len(order)); f = new[f]; v, t, o = m.v[order], m.t[order], m.o[order]; assert len(v) < 65536
    size = max(np.abs(v).max() / 16000, .004, getattr(m, 'step', 0.)); q = np.round(v / size).astype(int); d = np.diff(q, axis=0, prepend=0); z = np.where(d < 0, -d * 2 - 1, d * 2); high = np.maximum.accumulate(np.r_[-1, f.ravel()])[:-1] + 1; g = high - f.ravel(); two = lambda a: np.r_[a & 255, a >> 8].astype(np.uint8)
    return size, len(v), len(f), np.concatenate([two(z[:, i]) for i in range(3)] + [t.astype(np.uint8), (np.round(np.clip(o, 0, 1) * 24) * 10).astype(np.uint8), two(g)])


def save(path):
    """[name, [size of a step, corners, triangles, until how far] for each version], then all bytes in that order; places are [part, x, y, z, turn, scale, seed]."""
    rows, data = [], []; names = {n: i for i, (n, _) in enumerate(PARTS)}
    for name, l in PARTS:
        row = []
        for m, far in l: s, n, k, b = packed(m); row.append([round(s, 7), n, k, far]); data.append(b)
        rows.append([name, *row])
    short = lambda v, n: int(v) if round(v, n) == int(v) else round(v, n); at = [[names[n], short(x, 2), short(y, 2), short(z, 2), short(t % 360, 1), short(s, 3), int(e)] for n, x, y, z, t, s, e in sorted(PUT, key=lambda q: (names[q[0]], q[1]))]
    z = zlib.compressobj(9, zlib.DEFLATED, -15); z = z.compress(np.concatenate(data).tobytes()) + z.flush(); text = json.dumps(dict(tones=TONES, parts=rows, put=at, screens=SCREENS, data=base64.b64encode(z).decode()), separators=(',', ':')); open(path, 'w').write(text); print(len(rows), 'parts,', len(at), 'places,', sum(r[2] for q in rows for r in q[1:]), 'triangles,', len(text) // 1000, 'KB')
