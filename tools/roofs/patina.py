"""Finds plants on roofs (site/data/u/) that are none: green copper, as on Grand Central, where a joint or a shadow looked like a shrub.      usage: PHOTO_WORK=<folder for tiles> python3 tools/roofs/patina.py site/data      about five minutes the first time

The city's photo of 2016 was taken in summer with a high sun. Old copper is a pale green with more blue in it than red, leaves have more red than blue. Where a good part of what lies within 5 m is such copper, nothing grows, nor among such places. Roofs painted green and artificial turf go the same way.
Writes patina.json next to it, the places as in gone.json; settle.py leaves the plants and lawns there out.
"""
import glob
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy.spatial import cKDTree

from common import CELL, columns, packed, unzip

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('PHOTO_WORK', '/tmp/patina'); Z = 19
URL = 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2016/MapServer/tile/%d/%d/%d'
SURE = [(-2301.1, 2523.8, 64), (-2200, 3159.8, 60), (-3404.3, -4135.4, 36)]   # Grand Central, St. Patrick's and Brooklyn Borough Hall: nothing grows there at all


def pixel(x, y): lon, lat = x / 84478 - 73.95, np.radians(y / 111049 + 40.73); n = 2 ** Z * 256; return (lon + 180) / 360 * n, (1 - np.arcsinh(np.tan(lat)) / np.pi) / 2 * n


def load(t):
    import urllib.request
    f = f'{WORK}/{Z}_{t[0]}_{t[1]}.jpg'
    for _ in range(3):
        if os.path.exists(f): break
        try: b = urllib.request.urlopen(URL % (Z, t[1], t[0]), timeout=30).read(); open(f + '.part', 'wb').write(b); os.replace(f + '.part', f)
        except Exception: pass
    im = cv2.imread(f) if os.path.exists(f) else None; return im if im is not None and im.shape == (256, 256, 3) else np.zeros((256, 256, 3), np.uint8)


def copper(im):
    """Which pixels are old copper: B, G, R; pale, green, and rather blue than red."""
    b, g, r = (cv2.GaussianBlur(im, (0, 0), .8)[..., k].astype(int) for k in range(3)); return (g > r + 12) & (b > r + 5) & (g >= b - 3) & (g > 95)


def share(x, y, reach=5):
    """How much of what lies around each place is copper."""
    os.makedirs(WORK, exist_ok=True); u, v = pixel(x, y); lon = 2 ** Z * 256 / 360 / 84478; r = int(np.ceil(reach * lon)); tx, ty = (u // 256).astype(int), (v // 256).astype(int); tiles = {}; order = {}
    for k, t in enumerate(zip(tx.tolist(), ty.tolist())): order.setdefault(t, []).append(k)
    out = np.zeros(len(x)); a = np.arange(-r, r + 1); disc = (a[:, None] ** 2 + a[None] ** 2 <= r * r)
    def one(t):
        big = np.zeros((768, 768, 3), np.uint8); near = {(t[0] + i, t[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if any(-r <= u[k] - 256 * (t[0] + i) < 256 + r and -r <= v[k] - 256 * (t[1] + j) < 256 + r for k in order[t])}
        for q in near: big[(q[1] - t[1] + 1) * 256:(q[1] - t[1] + 2) * 256, (q[0] - t[0] + 1) * 256:(q[0] - t[0] + 2) * 256] = load(q)
        m = copper(big)
        for k in order[t]: X, Y = int(u[k]) - 256 * t[0] + 256, int(v[k]) - 256 * t[1] + 256; out[k] = m[Y - r:Y + r + 1, X - r:X + r + 1][disc].mean()
    with ThreadPoolExecutor(24) as p: list(p.map(one, order))
    return out


def places(site):
    """Everything green in u/: x, y, whether it is a lawn, and its square."""
    out = []
    for f in sorted(glob.glob(f'{site}/u/*_*.json')):
        for k, v in json.load(open(f)).items():
            i, j = map(int, k.split('_')); c = columns(unzip(v)); q = c['kind'] < 2; corner = np.r_[0, np.cumsum(c['ring'])]; first = np.r_[0, np.cumsum(c['rings'])]
            out += [(i * CELL + x / 10, j * CELL + y / 10, 0, k) for x, y in zip(c['x'][q], c['y'][q])] + [(i * CELL + c['X'][corner[first[s]]:corner[first[s] + 1]].mean() / 10, j * CELL + c['Y'][corner[first[s]]:corner[first[s] + 1]].mean() / 10, 1, k) for s in range(c['S']) if c['Kind'][s] == 0]
    return out


if __name__ == '__main__':
    P = places(sys.argv[1]); x, y = np.array([p[0] for p in P]), np.array([p[1] for p in P]); f = WORK + '/share.npy'; q = np.load(f) if os.path.exists(f) else np.zeros(0); q = q if len(q) == len(P) else share(x, y); np.save(f, q)
    no = q > .3; far, k = cKDTree(np.c_[x, y]).query(np.c_[x, y], k=9, distance_upper_bound=15); ok = np.isfinite(far); no |= (q > .1) & ((ok & no[np.minimum(k, len(x) - 1)]).sum(1) > .5 * ok.sum(1))   # what stands among them
    for a, b, r in SURE: no |= np.hypot(x - a, y - b) < r
    out = {k: (np.frombuffer(unzip(v), '<u2').reshape(-1, 2) / 10).tolist() for k, v in json.load(open(HERE + '/patina.json')).items()} if os.path.exists(HERE + '/patina.json') else {}   # those found before are gone from u/ by now
    for p, n in zip(P, no):
        if n: i, j = map(int, p[3].split('_')); out.setdefault(p[3], []).append((p[0] - i * CELL, p[1] - j * CELL))
    json.dump({k: packed(np.round(np.array(sorted(set(map(tuple, v)))) * 10).astype('<u2').tobytes()) for k, v in sorted(out.items())}, open(HERE + '/patina.json', 'w'), indent=0); print(int(no.sum()), 'of', len(P), 'plants and lawns stand on copper')
