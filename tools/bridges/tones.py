#!/usr/bin/env python3
"""How light the pavement of every bridge and raised road is, from the city's aerial photo of 2024: old concrete is almost white, fresh asphalt nearly black.

usage: python3 tools/bridges/tones.py WORK site/data      (run it after pack.py and before clear.py; loads about 1,800 tiles of the photo into WORK/ort. Needs numpy, pillow and shapely)

Writes into bridges.json: `tones`, two hex digits for every deck of a tile, in their order, and `tone` for the great bridges; the grey in the photo, 0 to 255. Cars, shade and lines are left out: it is the middle
of the lighter half of up to 60 places on the deck. Between trusses the photo shows more steel than road, so there it is a guess (118).
"""
import json
import math
import os
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely
from PIL import Image

from clear import decks, numbers, unpack

Z, URL = 18, 'https://tiles.arcgis.com/tiles/yG5s3afENB5iO9fj/arcgis/rest/services/NYC_Orthos_2024/MapServer/tile/%d/%d/%d'
work, site = sys.argv[1:3]; os.makedirs(work + '/ort', exist_ok=True); shapes = decks(site)[0].geometries; rng = np.random.default_rng(1); spots, own = [], []
for k, g in enumerate(shapes):
    q = g.buffer(-1.8); q = g if q.is_empty or q.area < 20 else q; a = np.c_[rng.uniform(q.bounds[0], q.bounds[2], 600), rng.uniform(q.bounds[1], q.bounds[3], 600)]; a = a[shapely.contains_xy(q, *a.T)][:60]; spots.append(a); own += [k] * len(a)
(x, y), own = np.concatenate(spots).T, np.array(own); n = 2 ** Z * 256; x = (x / 84478 - 73.95 + 180) / 360 * n; y = (1 - np.arcsinh(np.tan(np.radians(y / 111049 + 40.73))) / math.pi) / 2 * n; tile = np.c_[x // 256, y // 256].astype(int)


def get(t):
    f = f'{work}/ort/{Z}_{t[0]}_{t[1]}.jpg'
    if os.path.exists(f): return
    try: open(f, 'wb').write(urllib.request.urlopen(URL % (Z, t[1], t[0]), timeout=30).read())
    except urllib.error.HTTPError: pass   # outside the city


with ThreadPoolExecutor(12) as e: list(e.map(get, {tuple(t) for t in tile.tolist()}))
grey = np.full(len(x), np.nan)
for t in np.unique(tile, axis=0):
    f = f'{work}/ort/{Z}_{t[0]}_{t[1]}.jpg'; k = np.flatnonzero((tile == t).all(1))
    try: grey[k] = np.asarray(Image.open(f).convert('RGB')).mean(2)[y[k].astype(int) % 256, x[k].astype(int) % 256]
    except (OSError, ValueError): pass
tone = []
for k in range(len(shapes)):
    q = grey[own == k]; q = q[np.isfinite(q)]; a, b = np.percentile(q, [45, 85]) if len(q) > 7 else (0, 0); tone.append(float(np.mean(q[(q >= a) & (q <= b)])) if len(q) > 7 else 125.)
near = shapely.STRtree(shapes)
for k in [k for k, g in enumerate(shapes) if tone[k] < 90 and g.area < 1500]:   # a short piece in the shade of a house stood out as a black patch: it is as light as the largest one it touches
    q = [i for i in near.query(shapes[k], predicate='dwithin', distance=.5) if i != k and shapes[i].area > shapes[k].area]
    if q: tone[k] = max(tone[k], min(tone[max(q, key=lambda i: shapes[i].area)], 130))
file = json.load(open(f'{site}/bridges.json')); at = 0
for g in file['great']: n = len(g['high']) - 1; g['tone'] = round(min(150, float(np.median(tone[at:at + n])))) if g['kind'] != 'lever' and n else 118; at += n
file['tones'] = {}
for t, d in file['tiles'].items(): n = numbers(bytes(unpack(d)))[0][0]; file['tones'][t] = ''.join('%02x' % round(v) for v in tone[at:at + n]); at += n
assert at == len(shapes); json.dump(file, open(f'{site}/bridges.json', 'w'), separators=(',', ':')); json.dump({'great': file['great']}, open(f'{site}/bridges-far.json', 'w'), separators=(',', ':')); print(len(tone), 'decks', np.percentile(tone, [5, 50, 95]).round())
