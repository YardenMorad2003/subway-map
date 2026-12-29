"""Parapets for drawn buildings: a low wall round each level roof, with a lighter rim and the dark of its shaded foot, so that a roof lies in its building instead of on top of it. build.py calls rimmed() for all of them.

usage: python3 tools/icons/rims.py site/data      measures how high they are in the city's laser scan of 2017 ($PHOTO_WORK/shapes/scan, fetched with --fetch) and writes rims.json, which rimmed() uses from then on
       python3 tools/icons/rims.py site/data --only upper_west      the same for the buildings of one file, into rims-upper_west.json

Measured: the height, to about 20 cm, for buildings that the scan knows. All others get one metre. Their colours follow the wall and are by eye.
"""
import glob
import json
import os
import re
import sys

import numpy as np
import shapely

from kit import shared, STYLES

HERE = os.path.dirname(os.path.abspath(__file__)); SHIFT = np.array([-.122, .918]); STEP = .5   # as in tools/shapes/roofs.py; the scan has two points to a metre
LEAST, THICK, FOOT, MOST = 50., .45, .6, 260   # smallest roof that gets one, m2; how thick it is and how far its dark inside leans in, m; triangles for one building, its largest roofs first
BARE = re.compile(r'stadium|field\b|arena|temple|chapel|statue|tomb\b|monument|bridge|memorial|gate\b|arch\b|being built|vent|gantry|crane|tank|dome\b|greenhouse|ferry|pier\b|tram|egg|oculus|vessel', re.I)   # roofs of another kind


def levels(b):
    """The level roofs of a building in its own axes, each as the part one sees from above: [(height, shape)], and the shape of whatever slopes."""
    flat, slope = {}, []
    for id_, p in b.faces:
        q = np.c_[p[:, :2] @ b.R.T, p[:, 2]]; n = np.cross(q - q[0], np.roll(q, -1, 0) - q[0]).sum(0) / 2; l = np.linalg.norm(n)
        if l < .5 or abs(n[2]) < .05 * l or q[:, 2].mean() < 6: continue
        g = shapely.make_valid(shapely.Polygon(q[:, :2]))
        if abs(n[2]) > .985 * l and np.ptp(q[:, 2]) < .4: flat.setdefault(round(q[:, 2].mean() * 2) / 2, []).append((q[:, 2].mean(), g, id_))
        else: slope.append(g)
    out, slopes = [], shapely.union_all(slope) if slope else shapely.Polygon(); above = slopes
    for k in sorted(flat, reverse=True):
        z = max(v for v, *_ in flat[k]); g = shapely.buffer(shapely.union_all([v for _, v, _ in flat[k]]), .06, join_style='mitre'); seen = shapely.make_valid(g - above); above = above | g; photo = shapely.union_all([v for _, v, i in flat[k] if not i])
        for q in shapely.get_parts(seen):
            if q.geom_type != 'Polygon' or q.area < 12: continue
            q = shapely.get_parts(shapely.simplify(shapely.buffer(q, -.06, join_style='mitre'), .25)); q = max(q, key=shapely.area) if len(q) else None
            if q is not None and q.area > 10 and q.geom_type == 'Polygon': out.append((z, q, q.intersection(photo).area > .5 * q.area))
    return out, slopes


def measure(b, scan):
    """[[x, y, height of a roof, of its parapet], ...], or None if the scan shows something else there."""
    import cv2
    roofs, _ = levels(b)
    if not roofs: return None
    x0, y0, x1, y1 = shapely.total_bounds([g for _, g, _ in roofs]); x0, y0 = x0 - 12, y0 - 12; n, m = int((x1 + 12 - x0) / STEP) + 1, int((y1 + 12 - y0) / STEP) + 1
    X, Y = np.meshgrid(x0 + (np.arange(n) + .5) * STEP, y0 + (np.arange(m) + .5) * STEP); S = scan(np.stack([X, Y], -1) @ b.R + (b.x, b.y)); Z = np.zeros((m, n)); pts = shapely.points(X, Y); masks = [(z, g, shapely.contains(g, pts)) for z, g, _ in roofs]; box = np.ones((3, 3), np.uint8)
    for z, _, k in masks: Z[k] = np.maximum(Z[k], z)
    low = S[(Z == 0) & (S > -5)]; ground = np.percentile(low, 4) if len(low) > 50 else 8.; D = np.where(S > -5, S - Z, np.nan); d = D[(Z > 8) & (np.abs(D - ground) < 7)]
    if len(d) < .3 * (Z > 8).sum() or not len(d): return None
    h, e = np.histogram(d, np.arange(ground - 7, ground + 7, .25)); h = h + np.roll(h, 1) + np.roll(h, -1); g0 = e[h.argmax()] + .125; out = []
    for z, g, k in masks:
        if k.sum() < 60: continue
        T = np.where(k, D - g0, np.nan); r = T[k & (np.abs(T) < 4)]
        if len(r) < .3 * k.sum(): continue
        h, e = np.histogram(r, np.arange(-4, 4.01, .25)); T = T - e[h.argmax()] - .125; near = cv2.dilate((Z > z + .5).astype(np.uint8), box, iterations=2) > 0; rim = T[k & ~(cv2.erode(k.astype(np.uint8), box, iterations=2) > 0) & ~near & (T > -1) & (T < 9)]; at = shapely.point_on_surface(g)
        if len(rim) > 12: out.append([round(at.x, 1), round(at.y, 1), round(float(z), 1), round(float(np.percentile(rim, 80)), 1)])
    return out


def crossing(a, u, d, b, v, e):
    """Where two edges meet once they have moved inward by d and e."""
    nu, nv = np.array([-u[1], u[0]]), np.array([-v[1], v[0]]); det = u[0] * v[1] - u[1] * v[0]
    if abs(det) < .05: return b + nv * e
    p = a + nu * d; w = b + nv * e - p; out = p + u * (w[0] * v[1] - w[1] * v[0]) / det; return out if np.hypot(*(out - b)) < 4 * max(d, e, .1) else b + nv * e


def rim(b, known, solid):
    roofs, slope = levels(b); walls = {}; count = 0
    for s, p in b.faces:
        z = p[:, 2]
        if s and np.ptp(z) > 6: walls[s] = walls.get(s, 0) + np.ptp(z) * np.hypot(*np.ptp(p[:, :2], 0))
    if not walls: return 0
    row = STYLES[max(walls, key=walls.get)]; wall = np.array(row[8:11]); wall = wall if row[2] == 3 or (row[5] - row[4]) * (row[7] - row[6]) < .55 else (wall + np.array(row[12:15])) / 2
    side, cap, dark = solid(wall * .92, .1 if row[11] > .2 else 0.), solid(np.minimum((wall + wall @ (.3, .6, .1)) * .575 + .07, .5), 0.), solid((min(float(wall @ (.3, .6, .1)) * .3, .08) + .015) * np.array((1.08, 1., .92)), 0.); put = lambda s, f: b.faces.append((s, np.c_[np.asarray(f, float)[:, :2] @ b.R, np.asarray(f, float)[:, 2]]))
    # Walls that already stand round a roof higher than it: a parapet of their own.
    stand = [(np.c_[p[:, :2] @ b.R.T, p[:, 2]]) for s, p in b.faces if np.ptp(p[:, 2]) > .3 and np.hypot(*np.ptp(p[:, :2], 0)) > .5]; lines = np.array([shapely.LineString([q[q[:, :2] @ w == (q[:, :2] @ w).min()][0][:2], q[q[:, :2] @ w == (q[:, :2] @ w).max()][0][:2]]) for q in stand for w in [np.array([1., .013])]]); tops = np.array([q[:, 2].max() for q in stand]); tree = shapely.STRtree(lines)
    for z, g, photo in sorted(roofs, key=lambda r: -r[1].area):
        if count > MOST: break
        if g.area < LEAST or z < 9 or not photo: continue
        near = [q for q in known or [] if abs(q[2] - z) < .6]; high = min(near, key=lambda q: np.hypot(q[0] - g.centroid.x, q[1] - g.centroid.y))[3] if near else 1.
        high = min(max(high, .5), 4.5); over = shapely.union_all([q for v, q, _ in roofs if v > z + .4] + [slope]); p = np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]; m = len(p); r = np.roll(p, -1, 0); t = r - p; l = np.hypot(*t.T); u = t / np.maximum(l, 1e-6)[:, None]; mid = (p + r) / 2
        free = ~shapely.dwithin(over, shapely.points(mid + np.c_[u[:, 1], -u[:, 0]] * .3), .05) if not over.is_empty else np.ones(m, bool)
        i, j = tree.query(shapely.points(mid), predicate='dwithin', distance=.25); free[i[tops[j] > z + .35]] = False
        inner, foot = (np.array([crossing(p[i - 1], u[i - 1], d[i - 1], p[i], u[i], d[i]) for i in range(m)]) for d in (np.where(free, THICK, 0.), np.where(free, THICK + FOOT, 0.)))
        for i in range(m):
            if not free[i] or l[i] < .3: continue
            j = (i + 1) % m; a, c, e, f, k, q = p[i], p[j], inner[j], inner[i], foot[j], foot[i]; put(side, [(*a, z), (*c, z), (*c, z + high), (*a, z + high)]); put(cap, [(*a, z + high), (*c, z + high), (*e, z + high), (*f, z + high)]); put(dark, [(*k, z + .04), (*q, z + .04), (*f, z + high), (*e, z + high)]); count += 6
    return count


def famous():
    """Those that famous.js draws in detail, with parapets of their own."""
    from ground import famous as names; return names()


def rimmed(all_):
    known = {}; [known.update(json.load(open(f))) for f in sorted(glob.glob(f'{HERE}/rims*.json'))]; skip, styles, n, done = famous(), {}, 0, 0
    def solid(colour, shine):
        c = shared(colour); k = (*c, shine)
        if k not in styles: styles[k] = len(STYLES); STYLES.append([1, 1, 3, 0, 0, 0, 0, 0, *c, shine, *c, 0, *c, 0, 0, 0, 0, 0])
        return styles[k]
    for b in all_:   # b.tops: its own file has seen to its roofs (uptown.py)
        if b.name in skip or getattr(b, 'tops', False) or BARE.search(b.name): continue
        k = rim(b, known.get(b.name), solid); n += k; done += k > 0
    print(done, 'buildings got parapets,', n, 'triangles,', len(styles), 'styles')


class Scan:
    def __init__(self, folder): self.folder, self.held = folder, {}

    def __call__(self, p):
        """Heights above the sea at places on the map, -99 where there is none."""
        q = (p - SHIFT) * 2; t = np.floor(q / 1000).astype(int); out = np.full(p.shape[:-1], -99.)
        for x, y in {tuple(v) for v in t.reshape(-1, 2).tolist()}:
            if (x, y) not in self.held: f = f'{self.folder}/{x}_{y}.npy'; self.held[x, y] = np.load(f, mmap_mode='r') if os.path.exists(f) else None
            if self.held[x, y] is None: continue
            k = (t[..., 0] == x) & (t[..., 1] == y); a = np.clip((q[k] - (x * 1000, y * 1000)).astype(int), 0, 999); v = self.held[x, y][a[:, 1], a[:, 0]].astype(float); out[k] = np.where(v > 0, (v - 1000) / 100, -99.)
        return out


if __name__ == '__main__':
    import importlib
    sys.path.insert(0, HERE); from build import PARTS, from_, single
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None; all_ = single([from_(b, p) for p in PARTS if (not only or p == only) and os.path.exists(f'{HERE}/{p}.py') for b in importlib.import_module(p).buildings()])
    if '--fetch' in sys.argv:
        sys.path.insert(0, HERE + '/../shapes'); import scan; from concurrent.futures import ThreadPoolExecutor
        os.makedirs(scan.OUT, exist_ok=True); todo = sorted({(int((b.x + a) // 500), int((b.y + c) // 500)) for b in all_ for a in (-70, 70) for c in (-70, 70)}); part, parts = map(int, sys.argv[-2:])
        with ThreadPoolExecutor(16) as threads:
            for x, y in todo[part::parts]:
                try: scan.tile(threads, x, y, 9)
                except Exception as e: print('failed', x, y, repr(e)[:150], flush=True)
        sys.exit()
    look = Scan(os.environ.get('PHOTO_WORK', '/tmp/w') + '/shapes/scan'); out = {b.name: f for b in all_ if (f := measure(b, look))}; json.dump(out, open(f'{HERE}/rims{"-" + only if only else ""}.json', 'w'), separators=(',', ':')); print(len(out), 'of', len(all_), 'measured')
