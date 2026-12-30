"""Halls and churches drawn one by one whose roof was level, although the laser scan shows a vault or a steep roof: the drill halls of three armouries in Brooklyn, storehouses in the Navy Yard, churches and schools.

steep.json holds, for each, the pieces that tools/shapes/pitched.mjs laid on the scan of 2017 (outline, form, height of the eaves, slope; to about 0.4 m), and for wide vaults the height at eleven places across. build.py calls steeped() once all shapes are made.
The walls keep the look that most of the old walls on that side had. Lost: small things that stood on the old roofs.
"""
import json
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); FILE = HERE + '/steep.json'


def under(P, k, ring):
    """The part of an outline (metres) where plane k is the lowest."""
    for j in range(len(P)):
        if j == k or len(ring) < 3: continue
        d = P[k] - P[j]; v = d[0] + ring @ d[1:]; out = []
        for a, b, p, q in zip(v, np.roll(v, -1), ring, np.roll(ring, -1, 0)):
            if a <= 0: out.append(p)
            if a < 0 < b or b < 0 < a: out.append(p + (q - p) * (a / (a - b)))
        ring = np.array(out)
    return ring


def arch(p):
    """A vault as the frame of planes() and its heights across: (function of a place, the lines along which it bends)."""
    X, Y = np.array(p['X']) / 10, np.array(p['Y']) / 10; d = np.c_[np.roll(X, -1) - X, np.roll(Y, -1) - Y]; e = d[np.hypot(*d.T).argmax()]; e = e / np.hypot(*e); n = np.array([-e[1], e[0]]); q = np.c_[X, Y]; u, v = q @ e, q @ n
    if np.ptp(u) < np.ptp(v): e, n = n, -e; v = q @ n
    if p['kind'] == 2: n = e; v = q @ n
    at = np.linspace(v.min(), v.max(), len(p['arch'])); return n, at


def bend(p):
    """(height at places [n, 2] in metres, list of level-edged strips [polygon with heights])"""
    from pitched import height, planes
    ring = np.c_[p['X'], p['Y']] / 10
    if 'arch' in p:
        n, at = arch(p); h = np.array(p['arch']) / 10; high = lambda q: np.interp(np.asarray(q) @ n, at, h); m = np.array([-n[1], n[0]]); g = shapely.make_valid(shapely.Polygon(ring)); parts = []
        for a, b in zip(at, at[1:]):
            s = shapely.Polygon([n * a - m * 9e3, n * a + m * 9e3, n * b + m * 9e3, n * b - m * 9e3]); parts += [np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:-1] for t in shapely.get_parts(shapely.intersection(g, s)) if t.geom_type == 'Polygon' and t.area > .05]
        return high, parts
    high = lambda q: height(p, *np.asarray(q).T)
    if not p['kind']: return high, [ring]
    P = planes(np.array(p['X'], float), np.array(p['Y'], float), p['kind'], p['step'], p['eaves'] / 10, p['rise']); return high, [r for r in (under(P, k, ring) for k in range(len(P))) if len(r) > 2]


def triangles(s):
    """An outline, even one that touches itself, in triangles."""
    for g in shapely.get_parts(shapely.make_valid(shapely.Polygon(s))):
        for g in shapely.get_parts(g):
            if g.geom_type != 'Polygon' or g.area < .05: continue
            g = shapely.simplify(shapely.set_precision(g, .02), .02)
            for h in shapely.get_parts(g):
                if h.geom_type == 'Polygon' and h.area > .05:
                    for t in shapely.get_parts(shapely.constrained_delaunay_triangles(h)): yield np.array(shapely.geometry.polygon.orient(t).exterior.coords)[:3]


def steeped(all_):
    if not os.path.exists(FILE): return
    sys.path.append(os.path.join(HERE, '..', 'shapes')); rows = json.load(open(FILE)); done = 0
    for b in all_:
        r = rows.get(b.name)
        if not r: continue
        sides = {}; off = np.array(r['corner']) - (b.x, b.y)   # the look of the old walls by the way they face, in eight parts, the largest first
        for s, p in b.faces:
            n = np.cross(p - p[0], np.roll(p, -1, 0) - p[0]).sum(0) / 2; a = np.linalg.norm(n)
            if a > 4 and abs(n[2]) < .3 * a and s: k = int(round(np.arctan2(n[1], n[0]) / np.pi * 4)) % 8; sides.setdefault(k, {}).setdefault(int(s), [0])[0] += a; w = sides.setdefault('all', {}).setdefault(int(s), [0]); w[0] += a
        if not sides: continue
        best = {k: max(v, key=lambda s: v[s][0]) for k, v in sides.items()}; look = lambda n: best.get(int(round(np.arctan2(n[1], n[0]) / np.pi * 4)) % 8, best['all']); faces = []; R = [np.c_[p['X'], p['Y']] / 10 for p in r['parts']]; H = [bend(p) for p in r['parts']]; G = [shapely.Polygon(q) for q in R]
        for i, (ring, (high, strips)) in enumerate(zip(R, H)):
            for s in strips:
                z = high(s)
                if len(s) > 4 or np.ptp(z) < .01:
                    for c in triangles(s): faces.append((0, np.c_[c + off, high(c)]))
                else: faces.append((0, np.c_[s + off, z]))
            for p, q in zip(ring, np.roll(ring, -1, 0)):
                d = q - p; l = np.hypot(*d)
                if l < .1: continue
                n = np.array([d[1], -d[0]]) / l; t = np.linspace(0, 1, max(3, int(l / .5))); m = p + d * t[:, None]; mine = high(m); beside = np.zeros(len(t))
                for j, g in enumerate(G):
                    if j != i:
                        w = shapely.contains_xy(g, m + n * .3)
                        if w.any(): beside[w] = np.maximum(beside[w], H[j][0](m[w] + n * .3))
                inner = beside[1:-1]
                if (inner > mine[1:-1] - .05).all(): continue
                foot = max(0, float(inner.min()) - .3) if (inner > 0).all() else 0.; keep = [0]   # the roof line along the wall, without the places that lie on a straight line
                for k in range(1, len(t) - 1):
                    if abs(mine[k + 1] - 2 * mine[k] + mine[k - 1]) > .004: keep.append(k)
                keep.append(len(t) - 1); line = [(*m[k], max(mine[k], foot + .05)) for k in keep]; f = np.array([(*p, foot), (*q, foot), *line[::-1]]); f[:, :2] += off; faces.append((look(n), f))
        b.faces = faces; done += 1
    print(done, 'halls and churches have their vault or steep roof')


if __name__ == '__main__':   # steep.py FITTED.json NAME ...: takes the fitted pieces of these names into steep.json; FITTED as the scan and pitched.py's fit() leave it, one row for each with name, corner of the square, points
    rows = {}
    for r in json.load(open(sys.argv[1])):
        if r['name'] not in sys.argv[2:]: continue
        parts = [{k: round(v, 4) if k == 'rise' else v for k, v in p.items()} for p in r['fit']['parts']]; x, y, z = (np.array(r[k]) for k in ('px', 'py', 'pz'))
        for p in parts:
            e = p.pop('err'); g = shapely.Polygon(np.c_[p['X'], p['Y']] / 10)
            if p['kind'] in (1, 2, 3) and g.area > 700 and e > .24:
                w = shapely.contains_xy(shapely.buffer(g, -1), x, y); p['arch'] = [0] * 11; n, at = arch(p); v = np.c_[x, y][w] @ n; h = [float(np.median(z[w][np.abs(v - a) < max(1.2, (at[1] - at[0]) / 3)])) if (np.abs(v - a) < 2).any() else np.nan for a in at]; h = np.array(h); ok = np.isfinite(h); p['arch'] = np.round(np.interp(np.arange(11), np.flatnonzero(ok), h[ok]) * 10).astype(int).tolist()
        rows[r['name']] = dict(corner=r['c'], parts=parts)
    json.dump(rows, open(FILE, 'w'), separators=(',', ':')); print(len(rows), 'of', len(sys.argv) - 2)
