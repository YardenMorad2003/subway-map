#!/usr/bin/env python3
"""Churches, halls, armouries and villas with steep roofs, which the city's 3-D model of 2014 cut into level steps like a staircase.

    PHOTO_WORK=/tmp/w python3 tools/shapes/pitched.py find site/data      measures them all in the laser scan and writes pitched.json; needs $PHOTO_WORK/shapes/scan (scan.py), numpy, opencv, shapely and node
    python3 tools/shapes/pitched.py site/data                             gives the houses of pitched.json their roofs in d/; after steps.py and since2014.py and before close.py; safe to run again

Measured (2017, two points to a metre, to about 0.3 m): where the roof rises and falls, how high eaves and ridges lie, where a tower or a wing begins. Only houses of which at least a third slopes evenly in the scan and most is level in d/. A roof steeper than 69 degrees, as on a spire, comes out as steep as d/ can say.
A house keeps its colours, its windows and which walls look onto a street. Small houses outside Manhattan have their own program (small-shapes.mjs).
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'icons')]
from missing import CELL, Square
FILE = HERE + '/pitched.json'; PAD = 60


def tilt(H, ok):
    """How steep the scan is at each place, and how far it lies from a level or leaning plane there, over 2.5 m."""
    import cv2
    W = ok.astype(np.float32); Z = np.where(ok, H, 0).astype(np.float32); n = H.shape; X = np.tile(np.arange(n[1], dtype=np.float32) / 2, (n[0], 1)); Y = np.tile(np.arange(n[0], dtype=np.float32)[:, None] / 2, (1, n[1]))
    f = lambda v: cv2.blur(v.astype(np.float64), (5, 5)); w = np.maximum(f(W), 1e-6); m = lambda v: f(W * v) / w
    z, x, y = m(Z), m(X), m(Y); xx, yy, xy = m(X * X) - x * x, m(Y * Y) - y * y, m(X * Y) - x * y; xz, yz, zz = m(X * Z) - x * z, m(Y * Z) - y * z, m(Z * Z) - z * z; D = np.maximum(xx * yy - xy * xy, 1e-6)
    a, b = (xz * yy - yz * xy) / D, (yz * xx - xz * xy) / D; return np.hypot(a, b), np.sqrt(np.maximum(zz - a * xz - b * yz, 0)), w > .5


def candidates(job):
    """Of one square: the houses that slope in the scan and are level on the map, with their points."""
    import cv2
    os.environ.setdefault('PHOTO_WORK', '/tmp/w'); sys.path.insert(0, HERE); import roofs   # tools/photo has a roofs.py, too
    k, text = job; q = Square(text); i, j = map(int, k.split('_')); c = np.array([i, j]) * CELL
    if not len(q.n): return []
    S, of = q.shapes(c); kind = (q.kind & 7)[q.n > 2]; top = q.top[q.n > 2] / 10; area = shapely.area(S); total = np.bincount(of, area, len(q.roofs)); want = np.flatnonzero(total >= 110); own = np.split(np.arange(len(of)), np.searchsorted(of, np.arange(1, len(q.roofs)))); scan = None; out = []
    for b in want:
        o = own[b]
        if area[o][kind[o] > 0].sum() > .45 * total[b]: continue
        if scan is None: scan = roofs.scan(i, j)
        x0, y0, x1, y1 = shapely.total_bounds(S[o]); X0, Y0, X1, Y1 = int((x0 - c[0] + PAD) * 2) - 8, int((y0 - c[1] + PAD) * 2) - 8, int((x1 - c[0] + PAD) * 2) + 9, int((y1 - c[1] + PAD) * 2) + 9
        if min(X0, Y0) < 0 or max(X1, Y1) > scan.shape[0]: continue
        s = scan[Y0:Y1, X0:X1]; ok = s > 0; H = s / 100. - 10; mask = np.zeros(s.shape, np.uint8)
        for g in S[o]:
            for p in shapely.get_parts(g):
                if p.geom_type == 'Polygon': cv2.fillPoly(mask, [np.round(((np.array(p.exterior.coords) - c + PAD) * 2 - [X0, Y0]) * 16 - 8).astype(np.int32)], 1, shift=4)
        inner = cv2.erode(mask, np.ones((3, 3), np.uint8)) > 0
        if inner.sum() < 200 or (ok & inner).sum() < .6 * inner.sum(): continue
        steep, rough, sure = tilt(H, ok & (mask > 0)); t = ((steep > .3) & (steep < 3) & (rough < .3) & sure & inner).sum() / inner.sum()
        if t < .33: continue
        g = shapely.union_all(shapely.buffer(S[o], .12, join_style='mitre')).buffer(-.12, join_style='mitre'); g = max(shapely.get_parts(g), key=lambda v: v.area)
        if g.geom_type != 'Polygon' or g.area < .93 * total[b]: continue
        hole = sum(shapely.Polygon(r).area for r in g.interiors)
        if hole > 8: continue
        g = shapely.simplify(shapely.Polygon(g.exterior), .25); ring = np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]
        out_ = (cv2.dilate(mask, np.ones((9, 9), np.uint8)) > 0) & (cv2.dilate(mask, np.ones((3, 3), np.uint8)) == 0) & ok
        if out_.sum() < 20: continue
        ground = float(np.percentile(H[out_], 12)); v, u = np.nonzero(inner & ok); z = H[v, u] - ground; p = shapely.point_on_surface(S[o[area[o].argmax()]])
        z0 = np.full(len(z), np.nan); at = np.c_[(u + .5 + X0) / 2 - PAD, (v + .5 + Y0) / 2 - PAD]
        for t_, g_ in zip(o, S[o]): here = shapely.contains_xy(g_, at + c); z0[here] = top[t_] if not kind[t_] else z[here]   # a leaning part counts as right
        seen = np.isfinite(z0); old = float(np.minimum(1, np.abs(z - z0))[seen].mean()) if seen.any() else 1.
        out.append(dict(k=k, old=round(old, 3), x=round(p.x, 1), y=round(p.y, 1), had=round(float(top[o[area[o].argmax()]]), 1), first=(q.start[b] / 10 + c).round(1).tolist(), tilt=round(float(t), 2), area=round(float(total[b])), parts=len(o), high=float(top[o].max()), X=np.round(ring[:, 0] * 10 - c[0] * 10).astype(int).tolist(), Y=np.round(ring[:, 1] * 10 - c[1] * 10).astype(int).tolist(),
                        px=np.round((u + .5 + X0) / 2 - PAD, 2).tolist(), py=np.round((v + .5 + Y0) / 2 - PAD, 2).tolist(), pz=np.round(z, 2).tolist(), ground=round(ground, 2)))
    return out


def planes(X, Y, kind, step, eaves, rise):
    """The planes of a sloping roof as planes() in site/js/shapes.js lays them: rows of [a, b, c] for a + b x + c y in metres, the roof is the lowest. X, Y in decimetres."""
    dx, dy = np.roll(X, -1) - X, np.roll(Y, -1) - Y; d = np.sqrt(dx * dx + dy * dy); q = 0
    for e in range(1, len(d)):
        if d[e] > d[q] + 1e-6: q = e
    c, s = dx[q] / d[q], dy[q] / d[q]; u, v = X * c + Y * s, Y * c - X * s; U, V, mu, mv = (u.max() - u.min()) / 20, (v.max() - v.min()) / 20, (u.max() + u.min()) / 20, (v.max() + v.min()) / 20; x, y = mu * c - mv * s, mu * s + mv * c
    if U < V: U, V, c, s = V, U, -s, c
    def plane(a, bu, bv): b, e = bu * c - bv * s, bu * s + bv * c; return [eaves + a - b * x - e * y, b, e]
    r, k = rise, step * .15; along = [plane(r * V * (1 + k), 0, -r), plane(r * V * (1 - k), 0, r)]; across = [plane(r * U * (1 + k), -r, 0), plane(r * U * (1 - k), r, 0)]; hip = [plane(r * V, 0, -r), plane(r * V, 0, r), plane(r * U, -r, 0), plane(r * U, r, 0)]
    return np.array({1: along, 2: across, 3: hip, 4: [plane(0, 0, r)], 5: [plane(0, r, 0)], 6: [*hip, plane(r * step * .3 * V, 0, 0)]}[kind])


def height(p, x, y):
    """How high the roof p is at the places x, y (metres)."""
    if not p['kind']: return np.full(np.shape(x), p['top'] / 10)
    P = planes(np.array(p['X'], float), np.array(p['Y'], float), p['kind'], p['step'], p['eaves'] / 10, p['rise']); return np.min([a + b * np.asarray(x) + c * np.asarray(y) for a, b, c in P], 0)


def squares(site):
    for f in sorted(os.listdir(site + '/d')):
        yield from json.load(open(f'{site}/d/{f}')).items()


def find(site, only=None):
    cores = int(os.environ.get('CORES', 3)); jobs = [v for v in squares(site) if not only or v[0] in only]
    with ProcessPoolExecutor(cores) as pool: L = [r for l in pool.map(candidates, jobs) for r in l]
    print(len(L), 'houses slope in the scan and are level on the map', flush=True); return L


def fit(L):
    cores = int(os.environ.get('CORES', 3)); W = tempfile.mkdtemp(); run = []
    for n in range(cores):
        json.dump([dict(X=r['X'], Y=r['Y'], x=r['px'], y=r['py'], z=r['pz'], small=int(r['area'] < 500 and r['high'] < 15), at=[r['x'], r['y']]) for r in L[n::cores]], open(f'{W}/{n}.json', 'w')); run.append(subprocess.Popen(['node', f'{HERE}/pitched.mjs', f'{W}/{n}.json', f'{W}/{n}.out']))
    for r in run: assert r.wait() == 0
    for n in range(cores):
        for r, a in zip(L[n::cores], json.load(open(f'{W}/{n}.out'))): r['fit'] = a
    return L


KEEP = ('k', 'x', 'y', 'had', 'area')


def good(r):
    """Is the new roof clearly nearer to the scan than the steps, and near enough?"""
    f = r['fit']
    if not f or not f['parts']: return False
    z = np.array(r['pz']); area = sum(shapely.Polygon(np.c_[p['X'], p['Y']]).area for p in f['parts']) / 100
    return f['err'] < .47 and f['err'] < .72 * r['old'] and np.median(z) > 2.8 and area > .85 * r['area'] and any(p['kind'] for p in f['parts']) and max(p['top'] for p in f['parts']) / 10 < max(r['high'] * 1.35 + 6, float(np.percentile(z, 99)) + 3)


def walls(parts, old, c):
    """Each part as Square.add wants it: corners, the foot of each wall, height, which edges look onto a street. No edge is cut, for the slope hangs on the longest one. old: the edges the house had, in map metres."""
    A, B, kind, foot = old; A, B = A - c, B - c; run = B - A; long_ = np.hypot(*run.T); way = run / np.maximum(long_, .01)[:, None]; G = [shapely.Polygon(np.c_[p['X'], p['Y']] / 10) for p in parts]; out = []
    for i, p in enumerate(parts):
        xy = np.c_[p['X'], p['Y']]; turn = 1 if shapely.LinearRing(xy).is_ccw else -1; F, E = [], []
        if turn < 0: xy = xy[::-1]
        for a, b in zip(xy / 10, np.roll(xy, -1, 0) / 10):
            d = b - a; l = np.hypot(*d)
            if l < .05: F.append(np.nan); E.append(False); continue
            d /= l; n = np.array([d[1], -d[0]]); t = np.linspace(min(.1, l / 4), l - min(.1, l / 4), max(3, int(l / .5))); m = a + d * t[:, None]; m2 = m + n * .3; mine = height(p, m[:, 0], m[:, 1]); next_ = np.zeros(len(t))
            for j, g in enumerate(G):
                if j == i: continue
                w = shapely.contains_xy(g, m2)
                if w.any(): next_[w] = np.maximum(next_[w], height(parts[j], m2[w, 0], m2[w, 1]))
            free = next_ <= 0; states = []
            if free.any():
                o = m[free]; along = ((o[:, None] - A) * way).sum(2); off = np.abs((o[:, None] - A) @ n); near = np.where((along > -.6) & (along < long_ + .6) & (way @ d > .85), off, 9.); k = near.argmin(1); k = k[near.min(1) < 1.2]; states = [(int(kind[e]), float(foot[e])) for e in k] or [(0, 0.)]
            if any(s[0] == 3 for s in states): F.append(0.); E.append(True)
            elif any(s[0] == 0 for s in states): F.append(0.); E.append(False)
            else:
                low = min([f for s, f in states if s == 2], default=np.inf); inner = next_[~free]
                if len(inner) and (inner < mine[~free] - .1).any(): low = min(low, max(.1, float(inner.min()) - .3))
                F.append(low if np.isfinite(low) and low < mine.max() - .1 else np.nan); E.append(False)
        out.append([xy.astype(np.int64), np.array(F), p, np.array(E)])
    return out


def begin(rings, at):
    """The house begins at the corner nearest to where it began, as in steps.py; a roof that leans or whose ridge lies beside the middle must not turn round by that."""
    k, i = min(((float(np.hypot(*(r[0] - at).T).min()), k, int(np.hypot(*(r[0] - at).T).argmin())) for k, r in enumerate(rings)))[1:]; p, f, z, e = rings[k]; rings = [[np.roll(p, -i, 0), np.roll(f, -i), z, np.roll(e, -i)], *rings[:k], *rings[k + 1:]]
    for r in rings:
        p, xy = r[2], r[0]
        if not p['kind']: continue
        t = xy.T / 10; want = height(p, *t); ways = [dict(p, X=xy[:, 0], Y=xy[:, 1], rise=p['rise'] * f, step=p['step'] * g) for f, g in ((1, 1), (1, -1), (-1, 1))]; r[2] = min(ways, key=lambda w: np.abs(height(w, *t) - want).max())
    return rings


def put(site, rows):
    from steps import edges; import clear; from missing import TALL, WIDE, far
    files, gone, low, distant, n = {}, [], [], [], 0; todo = {}
    for r in rows: i, j = map(int, r['k'].split('_')); files.setdefault(f'{i // 3}_{j // 3}', {}).setdefault(r['k'], []).append(r)
    for name, cells in files.items():
        d = json.load(open(f'{site}/d/{name}.json'))
        for k, l in cells.items():
            if k not in d: continue
            q = Square(d[k]); c = np.array([int(v) for v in k.split('_')]) * CELL; S, of = q.shapes(c); tree, ok = shapely.STRtree(S), np.flatnonzero(q.n > 2)
            for r in l:
                hit = [s for s in tree.query(shapely.Point(r['x'], r['y']), 'within') if abs(q.top[ok[s]] / 10 - r['had']) < .15 and not q.kind[ok[s]] & 7]
                if not hit: continue   # gone, drawn by hand, or done before
                b = of[hit[0]]; own = np.flatnonzero(of == b); area = shapely.area(S[own]).sum()
                if abs(area - r['area']) > .06 * area + 3: continue
                at = q.start[b]; rings = begin(walls(r['parts'], edges(q, b, c), c), at); gone.append([*(at / 10 + c).round(1).tolist(), .06]); low += [g.buffer(.5) for g in S[own]]; todo.setdefault((name, k), []).append((rings, q.wall[b], q.face[b], q.small[b], q.style[b] if q.styled else 0)); n += 1
                for p in r['parts']:
                    g = shapely.simplify(shapely.Polygon(np.c_[p['X'], p['Y']] / 10 + c), .5); z = (p['eaves'] + p['top']) / 20 if p['kind'] else p['top'] / 10
                    if g.geom_type == 'Polygon' and (z >= TALL or area >= WIDE and g.area > 200): distant.append((g, z))
    if not gone: return 0
    with tempfile.NamedTemporaryFile('w', suffix='.json') as t: json.dump(gone, t); t.flush(); print(subprocess.run(['node', f'{HERE}/../places/clear.mjs', site, t.name], check=True, capture_output=True, text=True).stdout.strip()[-200:])
    for name in sorted({a for a, _ in todo}):
        f = f'{site}/d/{name}.json'; d = json.load(open(f))
        for (a, k), l in todo.items():
            if a != name: continue
            q = Square(d[k])
            for rings, wall, face, small, style in l:
                q.add([(xy, foot, p['top'] / 10, e) for xy, foot, p, e in rings], wall, face, small, style); q.kind[-len(rings):] = [p['kind'] | p['step'] + 2 << 3 if p['kind'] else 24 for _, _, p, _ in rings]; L = [p for _, _, p, _ in rings if p['kind']]; o = q.sloping.reshape(3, -1); up = np.array([max(0, p['eaves']) for p in L], int); q.sloping = np.c_[o, [up & 255, up >> 8, [round(p['rise'] * 48) & 255 for p in L]]].ravel().astype(np.int64)
            d[k] = q.text()
        json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(clear.far(site, np.array(low), 'f'), 'out of f/'); far(site, distant); return n


if __name__ == '__main__':
    if sys.argv[1] == 'find':
        L = fit(find(sys.argv[2], sys.argv[3:])); json.dump(L, open('/tmp/w/ch/fit.json', 'w')); G = [r for r in L if good(r)]; print(sum(r['fit'] is not None for r in L), 'fitted,', len(G), 'better than the steps')
        rows = [dict({k: r[k] for k in KEEP}, parts=[{k: round(v, 4) if k == 'rise' else v for k, v in p.items() if k != 'err'} for p in r['fit']['parts']]) for r in G]; open(FILE, 'w').write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + '\n]\n')
    else: rows = json.load(open(FILE)); print(len(rows), 'on the list,', put(sys.argv[1], rows), 'have their steep roofs now')
