"""Reads the city's 3-D Building Model (flown in 2014) and finds which of its buildings stands on each of today's footprints.

usage: python3 tools/shapes/model.py      reads $PHOTO_WORK/shapes/model/DA_WISE_Multipatch and foot.pkl, writes shapes/da{1..20}.npz and match.npz
"""
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import shapely

RAW = os.environ.get('PHOTO_WORK', '/tmp/w'); W = RAW + '/shapes'
SHIFT = np.array([-.122, .918])   # the city's web data sit this far from its survey coordinates, which are in another datum
AREAS = range(1, 21)              # the model comes in 20 delivery areas


def read(area):
    """One delivery area as flat arrays: xyz (map metres, height in metres) and where each ring, face and building starts."""
    import pyogrio
    import pyproj
    _, _, g, v = pyogrio.raw.read(f'{W}/model/DA_WISE_Multipatch/DA{area}_3D_Buildings_Multipatch.gdb'); s = shapely.from_wkb(g); ok = ~shapely.is_missing(s); s = s[ok]
    polygons, building = shapely.get_parts(s, return_index=True); rings, face = shapely.get_rings(polygons, return_index=True); xyz, ring = shapely.get_coordinates(rings, include_z=True, return_index=True)
    lon, lat = pyproj.Transformer.from_crs(2263, 4326, always_xy=True).transform(xyz[:, 0], xyz[:, 1]); starts = lambda of, n: np.searchsorted(of, np.arange(n + 1)).astype(np.int64)
    np.savez(f'{W}/da{area}.npz', xyz=np.c_[(lon + 73.95) * 84478, (lat - 40.73) * 111049, xyz[:, 2] * .3048006096], ring=starts(ring, len(rings)), face=starts(face, len(polygons)), bld=starts(building, len(s)), doitt=v[1][ok])
    return area, len(s)


def load(area):
    d = dict(np.load(f'{W}/da{area}.npz')); d['xyz'][:, :2] += SHIFT; return d


def newell(d):
    """Normal of every ring, as long as the ring's area."""
    x, r = d['xyz'], d['ring']; after = np.arange(1, len(x) + 1); after[r[1:] - 1] = r[:-1]
    a = x - np.repeat(x[r[:-1]], np.diff(r), axis=0); return np.add.reduceat(np.cross(a, a[after]), r[:-1]) / 2


def ground(area):
    """The outline each building of an area stands on: its largest face at the foot."""
    d = load(area); A = abs(newell(d)[:, 2]); r, X, bl = d['ring'], d['xyz'], d['bld']; b = np.repeat(np.arange(len(bl) - 1), np.diff(bl)); base = np.minimum.reduceat(np.minimum.reduceat(X[:, 2], r[:-1]), bl[:-1]); high = np.maximum.reduceat(X[:, 2], r[:-1])
    g = np.flatnonzero((A > 1) & (high - base[b] < .05)); g = g[np.lexsort((-A[g], b[g]))]; g = g[np.unique(b[g], return_index=True)[1]]
    at = np.concatenate([np.arange(r[i], r[i + 1]) for i in g]); P = shapely.make_valid(shapely.polygons(shapely.linearrings(X[at, :2], indices=np.repeat(np.arange(len(g)), r[g + 1] - r[g]))))
    return shapely.to_wkb(P), b[g], base[b[g]], np.maximum.reduceat(high, bl[:-1])[b[g]], d['doitt'][b[g]], np.full(len(g), area)


def overlap(pair):
    """Shared area over joint area."""
    p, q = (shapely.from_wkb(v) for v in pair); both = shapely.area(shapely.intersection(p, q)); return both / (shapely.area(p) + shapely.area(q) - both)


if __name__ == '__main__':
    t = time.time(); F = shapely.make_valid(shapely.from_wkb(pd.read_pickle(f'{RAW}/foot.pkl').g.values)); B = shapely.to_wkb(F)
    with ProcessPoolExecutor(3) as pool:
        for area, n in pool.map(read, [a for a in AREAS if not os.path.exists(f'{W}/da{a}.npz')]): print('area', area, n, 'buildings', round(time.time() - t), 's', flush=True)
        P, n, base, top, doitt, area = (np.concatenate(v) for v in zip(*pool.map(ground, AREAS))); once = np.unique(doitt, return_index=True)[1]; P, n, base, top, area = (v[once] for v in (P, n, base, top, area))
        i, j = shapely.STRtree(F).query(shapely.point_on_surface(shapely.from_wkb(P)), predicate='within'); share = np.concatenate(list(pool.map(overlap, [(P[i[k:k + 20000]], B[j[k:k + 20000]]) for k in range(0, len(i), 20000)])))
    best = np.lexsort((-share, j)); best = best[np.unique(j[best], return_index=True)[1]]; i, j = i[best], j[best]; out = {k: np.zeros(len(F), int if k in ('da', 'n') else float) for k in ('iou', 'da', 'n', 'base', 'top')}
    for k, v in (('iou', share[best]), ('da', area[i]), ('n', n[i]), ('base', base[i]), ('top', top[i])): out[k][j] = v
    np.savez(f'{W}/match.npz', **out, area=shapely.area(F)); print('on a footprint of today:', round((out['iou'] > 0).mean(), 3), 'of footprints; a good match:', round((out['iou'] > .7).mean(), 3), round(time.time() - t), 's')
