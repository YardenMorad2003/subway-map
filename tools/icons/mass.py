"""The shape of buildings that the city's 3-D model doesn't have or has from before they were rebuilt, taken from the laser scan of 2017: every flat part of the roof becomes a block as high as it is.

usage: python3 tools/icons/mass.py FOOTPRINTS.geojson BIN ...      adds these buildings to mass-lower.json; needs scan_tops.py with what that needs
FOOTPRINTS: the city's building footprints of the area (NYC Open Data, 5zhs-2jue). A pitched roof comes out as steps: draw such a building by hand.
"""
import json
import os
import sys

import numpy as np
import shapely

FILE = os.path.dirname(os.path.abspath(__file__)) + '/mass-lower.json'; HELD = json.load(open(FILE)) if os.path.exists(FILE) else {}


def flats(bin_):
    """[(height, polygon)] in the building's own axes, its middle and turn."""
    d = HELD[str(bin_)]; one = lambda rings: max(shapely.get_parts(shapely.make_valid(shapely.Polygon(rings[0], rings[1:]))), key=lambda q: q.area)   # rounded to 10 cm two corners may fall together
    return [(z / 10, one([np.cumsum(np.reshape(r, (-1, 2)), 0) / 10 for r in rings])) for z, *rings in d['flats']], np.array(d['at']), d['turn']


def read(bin_):
    """Like kit.Model.read(): faces in map metres, the outline, the middle."""
    parts, mid, turn = flats(bin_); a = np.radians(turn); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); out = []; put = lambda p: out.append(np.c_[np.array([q[:2] for q in p]) @ R + mid, [q[2] for q in p]])
    for z, g in parts:
        for t in ([g] if not len(g.interiors) and g.convex_hull.area < g.area + .5 else shapely.get_parts(shapely.constrained_delaunay_triangles(g))): put([(*p, z) for p in shapely.orient_polygons(t).exterior.coords[:-1]])
        g = shapely.orient_polygons(g)
        for ring in (g.exterior, *g.interiors):
            p = np.array(ring.coords)
            for a_, b_ in zip(p, p[1:]):
                d = b_ - a_; l = np.hypot(*d)
                if l < .05: continue
                n = np.array([d[1], -d[0]]) / l; cuts, last = [0.], None   # what stands on the other side, and where that changes
                for s in np.arange(.25, l, .5) if l > .5 else [l / 2]:
                    q = shapely.Point(a_ + d / l * s + n * .3); h = max((k for k, o in parts if o.contains(q)), default=0.)
                    if last is None: last = h; hs = [h]
                    elif abs(h - last) > .3: cuts.append(s - .25); hs.append(h); last = h
                for s0, s1, h in zip(cuts, [*cuts[1:], l], hs):
                    if h < z - .3 and s1 - s0 > .3: u, v = a_ + d / l * s0, a_ + d / l * s1; put([(*u, h), (*v, h), (*v, z), (*u, z)])
    return out, shapely.transform(shapely.union_all([g for _, g in parts]), lambda c: c @ R + mid), mid


def tidy(near, level, least=20):
    """Small patches go to the neighbour they touch most. near: for each spot the number of its height, below 0 outside."""
    from scipy import ndimage
    while True:
        lab, m, of = np.zeros_like(near), 0, []
        for q in range(len(level)): l, c = ndimage.label(near == q); lab[l > 0] = l[l > 0] + m; m += c; of += [q] * c
        size = np.bincount(lab.ravel(), minlength=m + 1)[1:] / 4
        for i in np.argsort(size):
            if size[i] >= (least if level[of[i]] > 8 else 40): return near
            ring = ndimage.binary_dilation(lab == i + 1) & (lab > 0) & (lab != i + 1)
            if ring.any(): near[lab == i + 1] = np.bincount(near[ring]).argmax(); break
        else: return near


def spots(g, threads, most=1e9):
    """Height above the street for every half metre in the axes of an outline, on its ground plan; -9 outside."""
    import scan_tops as S
    from scipy import ndimage
    r = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords); d = r[1] - r[0]; turn = (np.degrees(np.arctan2(d[1], d[0])) + 29.24 + 45) % 90 - 45 - 29.24; a = np.radians(turn); R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]); mid = np.round(r[:4].mean(0), 1)
    own = shapely.transform(g, lambda c: (c - mid) @ R.T); x0, y0, x1, y1 = own.bounds; e = 8; k = 2; X, Y = np.meshgrid(np.arange(x0 - e, x1 + e, 1 / k) + .25, np.arange(y0 - e, y1 + e, 1 / k) + .25); W = np.stack([X, Y], -1) @ R + mid
    low = np.floor(W.min((0, 1))) - 2; w, h = ((np.ceil(W.max((0, 1))) + 2 - low) * 2).astype(int); L = S.heights(threads, *low, w, h)
    for _ in range(3): L = np.where(L < -90, ndimage.grey_dilation(L, 3), L)
    I = np.floor((W - low) * 2).astype(int); H = L[I[..., 1], I[..., 0]]; inside = shapely.contains_xy(own, X, Y); street = np.percentile(H[~ndimage.binary_dilation(inside, iterations=4) & (H > -90)], 12); H = ndimage.median_filter(H - street, 3)
    best = max(((i, j) for i in range(-4, 5) for j in range(-4, 5)), key=lambda q: ((np.roll(H, q, (0, 1)) > 5) & inside).sum() - 2 * (abs(q[0]) + abs(q[1]))); H = np.roll(H, best, (0, 1)); H = np.where(inside, np.where(H > most, 0, np.maximum(H, 0)), -9)   # `most`: a taller neighbour's wall may reach into the footprint
    return X, Y, H, own, mid, turn


def measure(bin_, g, threads, most=1e9, apart=8, least=20):
    """The flat parts of its roof. apart: how many steps of 25 cm two heights lie apart at least; least: the smallest part in square metres."""
    from scipy import ndimage
    X, Y, H, own, mid, turn = spots(g, threads, most); inside = H > -9
    # heights that many share, highest count first; every spot goes to the nearest of them
    v = H[inside]; n, at = np.histogram(v, np.arange(0, v.max() + 1.5, .25)); n = np.convolve(n, [1, 1, 1, 1, 1], 'same'); level = []
    while n.max() > 60: j = int(n.argmax()); level.append(float(np.median(v[np.abs(v - at[j] - .12) < .7]))); n[max(0, j - apart + 1):j + apart] = 0
    level = np.array(sorted(level)); near = np.abs(H[..., None] - level).argmin(-1); near[~inside] = -1; near = np.where(inside, ndimage.generic_filter(near, lambda q: np.bincount(q[q >= 0].astype(int)).argmax() if (q >= 0).any() else -1, 5), -1)
    near = tidy(near, level, least)
    # walls run along the building's axes: lines where many spots change height, and between them each field takes the height most of it has. The outline stays the footprint's
    lab = near + 2; lines = []
    for ax in (1, 0):
        n = (np.diff(lab, axis=ax) != 0).sum(1 - ax) / 2.; two = np.convolve(n, [.5, 1, .5], 'same'); at = []
        while two.max() > 3: j = int(two.argmax()); at.append(j + 1); two[max(0, j - 2):j + 3] = 0
        lines.append([0, *sorted(at), lab.shape[ax]])
    for y0_, y1_ in zip(lines[1], lines[1][1:]):
        for x0_, x1_ in zip(lines[0], lines[0][1:]): q = lab[y0_:y1_, x0_:x1_]; n = np.bincount(q[q > 1].ravel(), minlength=2) if (q > 1).any() else None; q[...] = n.argmax() if n is not None else 1
    lab = tidy(lab - 2, level, .6 * least) + 2; out = []; xs, ys = X[0, 0] - .25, Y[0, 0] - .25
    for v in np.unique(lab[lab > 1]):
        z = level[v - 2]; cells = [shapely.box(xs + x0_ / 2, ys + y0_ / 2, xs + x1_ / 2, ys + y1_ / 2) for y0_, y1_ in zip(lines[1], lines[1][1:]) for x0_, x1_ in zip(lines[0], lines[0][1:]) if lab[y0_, x0_] == v]
        for t in shapely.get_parts(shapely.make_valid(shapely.intersection(shapely.union_all(cells), shapely.simplify(own, .3)))):
            if t.geom_type == 'Polygon' and t.area > 6 and z > 2.5: out.append((round(z, 1), shapely.simplify(t, .15)))
    return dict(at=mid.tolist(), turn=round(turn, 1), flats=[[round(z * 10), *(np.diff(np.round(np.array(c.coords)[:-1] * 10).astype(int), axis=0, prepend=0).ravel().tolist() for c in (t.exterior, *t.interiors))] for z, t in out])


if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    path, *bins = sys.argv[1:]; F = {q['properties']['bin']: q for q in json.load(open(path))['features'] if q['geometry'] and q['properties'].get('bin') in bins}; threads = ThreadPoolExecutor(16)
    def one(b): return b, measure(b, shapely.make_valid(shapely.transform(shapely.from_geojson(json.dumps(F[b]['geometry'])), lambda c: (c + (73.95, -40.73)) * (84478, 111049))), threads, float(F[b]['properties'].get('height_roof') or 1e9) * .3048 * 1.2 + 10)
    with ThreadPoolExecutor(4) as work:
        for b, r in work.map(one, bins): HELD[b] = r; print(b, r['turn'], ' '.join(f"{z / 10:.0f}" for z, *_ in r['flats']), flush=True)
    json.dump(dict(sorted(HELD.items())), open(FILE, 'w'), separators=(',', ':'))
