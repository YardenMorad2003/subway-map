"""Downloads the city's laser scan of 2017 as height pictures: tiles of 500 m, two pixels to a metre, in centimetres + 1000 (0: no point).

usage: python3 tools/shapes/scan.py PART PARTS      after gather.py; writes $PHOTO_WORK/shapes/scan/{x}_{y}.npy. Run a few parts side by side, about 43 GB in all; run again to go on after a stop

NOAA keeps the scan as an octree of small LAZ files. Only the highest solid return counts, so a tree lets the roof below it through where the light got through.
"""
import io
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import laspy
import numba
import numpy as np
import pyproj
import urllib3

W = os.environ.get('PHOTO_WORK', '/tmp/w') + '/shapes'; OUT = W + '/scan'
URL = 'https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/entwine/geoid18/9306/'
WEST, SOUTH, SIDE = 562538., 4482568., 47488.   # the octree's box in UTM 18N, metres (from ept.json)
pool = urllib3.PoolManager(num_pools=4, maxsize=48, retries=urllib3.Retry(6, backoff_factor=.4, status_forcelist=[500, 502, 503, 504]), timeout=60)
TO_UTM = pyproj.Transformer.from_crs(4326, 6347, always_xy=True); COUNT = {}


def get(path): return pool.request('GET', URL + path).data


def pieces(west, south, east, north, deep):
    """Names of the octree's files in a box, from level 7 (coarser ones hold next to nothing) down to `deep`."""
    if not COUNT: COUNT.update(json.loads(get('ept-hierarchy/0-0-0-0.json')))
    out, todo = [], [(0, 0, 0, 0)]
    while todo:
        d, i, j, k = todo.pop(); name = f'{d}-{i}-{j}-{k}'; n = COUNT.get(name); s = SIDE / 2 ** d; a, b = WEST + i * s, SOUTH + j * s
        if n is None or a > east or a + s < west or b > north or b + s < south: continue
        if n == -1: COUNT.update(json.loads(get(f'ept-hierarchy/{name}.json'))); n = COUNT.get(name, 0)
        if d >= 7 and n > 0: out.append(name)
        if d < deep: todo += [(d + 1, 2 * i + p, 2 * j + q, 2 * k + r) for p in (0, 1) for q in (0, 1) for r in (0, 1)]
    return out


@numba.njit(cache=True)
def paint(G, X, Y, Z, kind, back, backs, sx, sy, sz, ox, oy, oz, A, tx, ty):
    for i in range(len(X)):
        if back[i] != backs[i] or not (kind[i] == 1 or kind[i] == 2 or kind[i] == 6): continue   # last returns that are ground, building or neither
        x, y = X[i] * sx + ox, Y[i] * sy + oy; a, b = x * A[0, 0] + y * A[1, 0] + A[2, 0] - tx, x * A[0, 1] + y * A[1, 1] + A[2, 1] - ty
        if a < 0 or b < 0 or a >= 500 or b >= 500: continue
        z = min(65535, max(1, int((Z[i] * sz + oz) * 100 + 1000))); p = int(b * 2) * 1000 + int(a * 2)
        if z > G[p]: G[p] = z


def tile(threads, tx, ty, deep):
    f = f'{OUT}/{tx}_{ty}.npy'
    if os.path.exists(f): return 0
    m = np.array([(x, y) for x in (0, 250, 500) for y in (0, 250, 500)], float) + (tx * 500, ty * 500); u = np.array(TO_UTM.transform(m[:, 0] / 84478 - 73.95, m[:, 1] / 111049 + 40.73)).T; c = u.mean(0)
    A = np.linalg.lstsq(np.c_[u - c, np.ones(9)], m, rcond=None)[0]; G = np.zeros(1000 * 1000, np.uint16); size = 0   # over 500 m a flat turn and stretch is exact to a centimetre
    for raw in threads.map(lambda k: get(f'ept-data/{k}.laz'), pieces(*(u.min(0) - 1), *(u.max(0) + 1), deep)):
        size += len(raw); p = laspy.read(io.BytesIO(raw)); h = p.header; q = p.points; small = lambda v: np.asarray(v).astype(np.uint8)
        paint(G, *(np.ascontiguousarray(v) for v in (q.X, q.Y, q.Z)), small(p.classification), small(p.return_number), small(p.number_of_returns), *h.scales, h.offsets[0] - c[0], h.offsets[1] - c[1], h.offsets[2], A, tx * 500., ty * 500.)
    np.save(f + '.part.npy', G.reshape(1000, 1000)); os.replace(f + '.part.npy', f); return size


def wanted():
    """Tiles with buildings on them, and how deep to read each: one level more where there are many tall ones."""
    d = np.load(f'{W}/city.npz'); corner = np.r_[0, np.cumsum(abs(d['n']))]; roof = np.r_[0, np.cumsum(d['np'])[:-1]]; at = np.floor(d['xy'][corner[roof]] / 500).astype(int); high = np.maximum.reduceat(d['top'], roof) > 15
    t, of = np.unique(at, axis=0, return_inverse=True); tall = np.bincount(of.ravel(), high); return [(int(x), int(y), 9 if n >= 8 else 8) for (x, y), n in zip(t, tall)]


if __name__ == '__main__':
    part, parts = map(int, sys.argv[1:3]); os.makedirs(OUT, exist_ok=True); todo = wanted()[part::parts]; t = time.time(); size = 0
    with ThreadPoolExecutor(24) as threads:
        for n, one in enumerate(todo):
            try: size += tile(threads, *one)
            except Exception as e: print('failed', one, repr(e)[:200], flush=True)
            if n % 10 == 9: print(n + 1, 'of', len(todo), round(size / 1e9, 2), 'GB', round(time.time() - t), 's', flush=True)
