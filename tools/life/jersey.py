"""Parks cars along the streets of New Jersey, for the cars seen from the air: adds squares to site/data/v/ and lists them as `v` in site/data/index.json.

usage: python3 tools/life/jersey.py site/data [CARS-NJ.npz]        (after tools/streets/jersey.py; again after tools/life/far.mjs, which writes site/data/v/ anew)
All of it is made up: which places are taken (about four of five in Hoboken, Jersey City and Union City, two of five further out), and the cars, which are drawn by lot from those that stand in Queens.
The packed form is the one of site/js/far-cars-data.js. 64 is added to the look of these cars: no better shapes take over close by (cars.js knows only the streets of the city), so far-cars.js draws them down to 45 m.
CARS-NJ.npz: the cars that tools/life/lots.py found in the parking lots there; those are real places, and colours about right. Without it the lots stay as empty as the ground's photo shows them.
"""
import base64
import collections
import json
import os
import sys
import zlib

import numpy as np
import shapely
from shapely.geometry import LineString

CELL, FILES, ALONE = 2000, 6, 64; site = sys.argv[1]; index = json.load(open(site + '/index.json')); streets = json.load(open(site + '/streets.json')); luck = np.random.default_rng(7); city = set(index['g'])
suburbs = set(json.load(open(site + '/w/index.json'))['cells']) if os.path.exists(site + '/w/index.json') else set()   # there tools/suburbs/far.mjs parks the cars, where the streets near the camera have theirs


def looks():
    """The cars that park in a file of Queens, the back-to-front mark taken off."""
    out = []
    for v in json.load(open(site + '/v/1_0.json')).values():
        b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8); rows, cars = np.frombuffer(b[:8].tobytes(), '<u4'); at = 16 + 7 * int(rows) + int(cars); out.append(b[at:at + int(cars)] & 63)
    out = np.concatenate(out); return out[(out % 12 != 9) & (out % 12 != 10)]   # no cabs


def lines():
    for k, v in streets.items():
        for l in v: yield k, l[0] if l[0] == 3 or l[1].endswith(('Street', 'Avenue')) else 0, np.cumsum(np.reshape(l[2:], (-1, 2)), 0) / 10   # 0: nobody parks there


all_ = [(k, kind, p) for k, kind, p in lines() if len(p) > 1 and abs(p[0, 0]) < 32000 and abs(p[0, 1]) < 32000]; tree = shapely.STRtree([LineString(p) for _, _, p in all_]); kinds = looks(); own = {}
P, K, L = [], [], []   # place and direction, row, line
row = 0
for n, (k, kind, p) in enumerate(all_):
    if not kind or k in city or k in suburbs: continue
    off = 4.3 if kind == 1 else 2.95
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        l = np.hypot(bx - ax, by - ay)
        if l < 14: continue
        u, v = (bx - ax) / l, (by - ay) / l; dense = ax > -9800 and by < 9500
        for side in (1, -1):
            s = np.arange(4 + luck.random() * 3, l - 4, 6.1); s = s + luck.random(len(s)) * .7; s = s[luck.random(len(s)) < (.82 if dense else .42)]
            if not len(s): continue
            P.append(np.stack([ax + u * s + v * off * side, ay + v * s - u * off * side, np.full(len(s), np.arctan2(v, u)), np.full(len(s), float(side)), s], 1)); K.append(np.full(len(s), row)); L.append(np.full(len(s), n)); row += 1
P, K, L = np.concatenate(P), np.concatenate(K), np.concatenate(L); C = np.array([f'{i}_{j}' for i, j in np.floor(P[:, :2] / CELL).astype(int)])   # main streets run on beyond their square
a, b = tree.query(shapely.points(P[:, :2]), predicate='dwithin', distance=8.5); bad = np.isin(C, [*city]); bad[a[b != L[a]]] = True   # not at a corner
P, K, C = P[~bad], K[~bad], C[~bad]; own_look = np.full(len(P), -1)
if len(sys.argv) > 2:
    TINTS = np.array([[int(t[i:i + 2], 16) for i in (0, 2, 4)] for t in 'e4e6e5 101114 4c5156 a2a7aa 1f3f6c 4c6d92 7f1a1c 2b4a3c 9a8f7c'.split()], float)   # as in site/js/far-cars-data.js
    q = np.load(sys.argv[2])['cars'].astype(float); c = np.array([f'{i}_{j}' for i, j in np.floor(q[:, :2] / CELL).astype(int)]); here = (np.isin(c, C) | np.isin(c, [*suburbs])) & ~np.isin(c, [*city]); q, c = q[here], c[here]
    grey = q[:, 4:7].mean(1, keepdims=True); hue = q[:, 4:7] - grey; hue *= np.clip((np.abs(hue).max(1, keepdims=True) - 11) / 13, 0, 1) * 1.7; own = TINTS.mean(1); tint = (np.sqrt((own[None] - grey) ** 2 + 4.84 * ((TINTS - own[:, None])[None] - hue[:, None]) ** 2 @ np.ones(3)) * .75 + luck.random((len(q), len(TINTS))) * 14).argmin(1); shape_ = luck.choice(3, len(q), p=[.46, .47, .07])
    P = np.concatenate([P, np.stack([*q[:, :3].T, np.where(luck.random(len(q)) < .5, 1., -1.), np.zeros(len(q))], 1)]); K = np.concatenate([K, row + np.arange(len(q))]); C = np.concatenate([C, c]); own_look = np.concatenate([own_look, tint + 12 * shape_]); print(len(q), 'cars in parking lots')
files = collections.defaultdict(dict); total = 0
two = lambda v: (lambda t: (t & 255).astype(np.uint8).tobytes() + (t >> 8).astype(np.uint8).tobytes())(np.asarray(v).astype(int)); one = lambda v: np.asarray(v).astype(np.uint8).tobytes()
for k in np.unique(C):
    i, j = map(int, k.split('_')); q = C == k; p, r = P[q], K[q]; new = np.r_[True, (np.diff(r) != 0) | (np.diff(p[:, 4]) > 50)]; first = np.flatnonzero(new); many = np.diff(np.r_[first, len(p)]); w = np.repeat(np.arange(len(first)), many); place = np.arange(len(p)) - first[w]
    split = place // 250; new = new | (split != np.r_[0, split[:-1]]); first = np.flatnonzero(new); many = np.diff(np.r_[first, len(p)]); w = np.repeat(np.arange(len(first)), many); gap = np.where(new, 0, np.round(np.r_[0, np.diff(p[:, 4])] * 5))
    o = own_look[q]; look = np.where(o < 0, luck.choice(kinds, len(p)), o) + ALONE + np.where((p[:, 3] < 0) ^ (luck.random(len(p)) < .06), 128, 0); x, y = (p[first, 0] - i * CELL) * 16, (p[first, 1] - j * CELL) * 16
    raw = np.array([len(first), len(p), 0, 0], '<u4').tobytes() + two(np.clip(np.round(x), 0, 65535)) + two(np.clip(np.round(y), 0, 65535)) + two(np.round((p[first, 2] / 2 / np.pi + 2) * 4096).astype(int) & 4095) + one(many) + one(gap) + one(look)
    z = zlib.compressobj(9, zlib.DEFLATED, -15); files[f'{i // FILES}_{j // FILES}'][k] = base64.b64encode(z.compress(raw) + z.flush()).decode(); total += len(p)
index['v'] = sorted(set(C.tolist())); old = 0
for f, v in files.items():
    f = f'{site}/v/{f}.json'; d = json.load(open(f)) if os.path.exists(f) else {}; d = {k: q for k, q in d.items() if k in city} | v; json.dump(d, open(f, 'w'), separators=(',', ':')); old += os.path.getsize(f)
json.dump(index, open(site + '/index.json', 'w'), separators=(',', ':')); print(total, 'cars in', len(index['v']), 'squares,', len(files), 'files of', old // 1024, 'KB')
