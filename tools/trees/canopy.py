"""Gives every tree in the city its height from the laser scan of 2017, and thins out woods whose crowns were drawn too small.

usage: python3 tools/trees/canopy.py WORK site      (needs numpy, scipy, numba, laspy[lazrs], pyproj, urllib3; about 4 GB pass through; run it after tools/tight.py and before ashore.py and tools/lawns/island.py)
WORK keeps the heights between runs, in {i}_{j}.npz. The scan is NOAA's copy of the city's, free to use; tools/shapes/scan.py says more. Its coarse level 7 is enough: about one point to two square metres.

Measured: how high the leaves are. A tree's width follows its height, as its kind grows; where the map of canopy (land cover, tools/photo/trees.py) already says how wide a crown can be, it stays near that.
In deep woods that map only says "leaves everywhere", and trees stood there as a grid of crowns of 4.7 m: there the tall ones take the room of their smaller neighbours.
Trees without points, or outside the city, keep their size. The size of a tree is stored in 16 steps; `SIZES` here and in site/js/trees.js must be the same.
"""
import glob, io, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import laspy, numba, numpy as np
from scipy.spatial import cKDTree
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'), os.path.join(os.path.dirname(os.path.abspath(__file__)), '../shapes')]
from tight import felled, trees

CELL, SIDE, STEP = 2000, 1000, 2000 / 4096   # metres; pixels of a height picture, two metres wide; a step of the trees' places
OLD = (1.2 + np.arange(16) / 15 * 5.6) * .88   # half the width of a crown, in metres, as it was stored
SIZES = 1.05 + 4.05 * (t := np.arange(16) / 15) + 4.9 * t ** 3   # and as it is now
HIGH = np.array([2.57, 3.22, 2.82, 3.35, 2.76, 2.67, 3.45, 2.23])   # how high the top of each kind is, in such halves, on 1.2 m of trunk: table in site/js/trees-near.js


@numba.njit(cache=True)
def paint(top, low, X, Y, Z, kind, back, backs, i0, j0, wide, high):
    for n in range(len(X)):
        a, b = int(np.floor(X[n] / 2)) - i0, int(np.floor(Y[n] / 2)) - j0
        if a < 0 or b < 0 or a >= wide or b >= high: continue
        z = Z[n]
        if kind[n] == 2: low[b, a] = min(low[b, a], z)
        elif kind[n] == 1 and backs[n] > 1 and back[n] == 1: top[b, a] = max(top[b, a], z)   # light that partly passed on: leaves


def heights(work, i, j, threads):
    """Pictures of a square: the top of the leaves and the ground, metres above the sea."""
    f = f'{work}/{i}_{j}.npz'
    if not os.path.exists(f):
        import scan
        m = np.array([(x, y) for x in (0, 1000, 2000) for y in (0, 1000, 2000)], float) + (i * CELL, j * CELL); u = np.array(scan.TO_UTM.transform(m[:, 0] / 84478 - 73.95, m[:, 1] / 111049 + 40.73)).T; c = u.mean(0); A = np.linalg.lstsq(np.c_[u - c, np.ones(9)], m, rcond=None)[0]
        top, low = np.full((SIDE, SIDE), -99, np.float32), np.full((SIDE, SIDE), 999, np.float32)
        def one(k):
            q = laspy.read(io.BytesIO(scan.get(f'ept-data/{k}.laz'))); x, y = np.asarray(q.x) - c[0], np.asarray(q.y) - c[1]; small = lambda v: np.asarray(v).astype(np.uint8)
            return x * A[0, 0] + y * A[1, 0] + A[2, 0], x * A[0, 1] + y * A[1, 1] + A[2, 1], np.asarray(q.z).astype(np.float32), small(q.classification), small(q.return_number), small(q.number_of_returns)
        for p in threads.map(one, scan.pieces(*u.min(0), *u.max(0), 7)): paint(top, low, *p, i * SIDE, j * SIDE, SIDE, SIDE)
        np.savez_compressed(f, top=top, low=low)
    d = np.load(f); return d['top'], d['low']


def ground(low):
    """The ground everywhere: the lowest point within some 25 m, larger where there is none."""
    from scipy.ndimage import median_filter, minimum_filter
    g = low.copy(); wide = 5
    while (g > 900).any() and wide < 260: near = minimum_filter(g, wide); g = np.where(g > 900, near, g); wide *= 2
    return median_filter(minimum_filter(g, 5)[::2, ::2], 5).repeat(2, 0).repeat(2, 1)


def square(text, top, low):
    x, y, kind = felled(text); n = len(x); X, Y = x * STEP, y * STEP; sort, street, was = kind >> 4 & 7, kind & 128 > 0, OLD[kind & 15]; size = was.copy(); tall = np.full(n, np.nan)
    if top is not None:
        leaf = top - ground(low); jj, ii = np.nonzero((leaf > 2.5) & (leaf < 42)); known = cKDTree(np.c_[ii * 2 + 1, jj * 2 + 1]) if len(ii) else None
        if known:
            z = leaf[jj, ii]; far, near = known.query(np.c_[X, Y], k=12, distance_upper_bound=6, workers=-1); reach = np.clip(was, 2.2, 6)[:, None]; v = np.where(far < reach, z[np.minimum(near, len(z) - 1)], np.nan)
            with np.errstate(all='ignore'): some = np.isfinite(v).sum(1) >= 3; tall[some] = np.nanpercentile(v[some], 65, axis=1)
    seen = np.isfinite(tall); fit = np.clip((tall - 1.2) / HIGH[sort], 1.1, 9.8); deep = ~street & (was > 4.5); size = np.where(~seen, was, np.where(deep, np.maximum(fit, 3.2), np.where(street, np.clip(fit, .85 * was, 1.25 * was), np.clip(fit, .9 * was, 1.3 * was))))
    keep = np.ones(n, bool); wood = np.flatnonzero(deep & seen)
    if len(wood) > 1:   # the widest first; each takes the room of the smaller ones whose trunks stand well inside its crown
        t = cKDTree(np.c_[X, Y][wood]); order = np.argsort(-size[wood] + (np.arange(len(wood)) * .618 % 1) * .8)
        for a in order:
            if not keep[wood[a]]: continue
            for b in t.query_ball_point(t.data[a], size[wood[a]] * .92):
                if b != a: keep[wood[b]] = False
    step = np.abs(SIZES[None] - size[:, None]).argmin(1); return x[keep], y[keep], ((kind & 240) | step)[keep], (n, keep.sum(), seen.sum(), np.nansum(tall))


if __name__ == '__main__':
    work, site = sys.argv[1:3]; os.makedirs(work, exist_ok=True); total = np.zeros(4); index = json.load(open(f'{site}/data/index.json'))
    if index.get('tall'): sys.exit('the trees have their heights already')
    with ThreadPoolExecutor(24) as threads:
        for f in sorted(glob.glob(f'{site}/data/t/*.json')):
            d = json.load(open(f))
            for k, text in d.items():
                i, j = map(int, k.split('_')); got = heights(work, i, j, threads) if k in index['g'] else (None, None); x, y, kind, about = square(text, *got); total += about; d[k] = trees(x, y, kind)
            if '--dry' not in sys.argv: json.dump(d, open(f, 'w'), separators=(',', ':'))
            print(f, total, flush=True)
    if '--dry' not in sys.argv: index['tall'] = 1; json.dump(index, open(f'{site}/data/index.json', 'w'), separators=(',', ':'))
    print('trees before and after, with a height, mean height:', *total[:3].astype(int), round(total[3] / total[2], 1))
