"""Puts the cars that tools/life/lots.py found in the city's parking lots into site/data/o/ (kinds 9 to 13, last byte 2, so that what makes the curbs' things leaves them alone).

usage: python3 tools/life/lots_put.py site/data CARS.npz [CARS-NJ.npz]      all lists at once; then node tools/life/far.mjs, tools/life/jersey.py; needs numpy and shapely, node; safe to run again
From the photo: where a car stands, along which line, and how light and which colour it is. Made up: which model it is and which end is the front.
Left out: what lies in a building, or where works.json already has a bus or trailer."""
import base64
import collections
import json
import math
import os
import subprocess
import sys
import zlib
from multiprocessing import Pool

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'roofs'), os.path.join(HERE, '..')]
from common import CELL as TILE, Roofs  # noqa: E402

SIDE = 2000
PAINTS = """import { register } from 'node:module'; const root = new URL('file://' + process.argv[1] + '/'); register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) { return s === 'three' ? { url: '${root}vendor/three.module.js', shortCircuit: true } : n(s, c); }`));
const { make } = await import(root + 'js/cars.js'); console.log(JSON.stringify([9, 10, 11, 12, 13].map(k => Array.from({ length: 256 }, (_, s) => { const m = make(k, s, true); return m.name === 'police' ? [9e9, 9e9, 9e9] : m.rgb; }))));"""


def start(site): global roofs; roofs = Roofs(site)


def under(part):
    """Which of these cars stand in a building."""
    i, j, on, x, y, turn = part
    if not roofs.raw(i, j): return on[:0]
    own, _ = roofs.square(i, j); X, Y = x - i * TILE, y - j * TILE; hit = np.zeros(len(on), bool)
    if own is None: return on[:0]
    for s in (-1.6, 0, 1.6): hit |= own[np.clip(((Y + s * np.sin(turn)) * 2).astype(int), 0, TILE * 2 - 1), np.clip(((X + s * np.cos(turn)) * 2).astype(int), 0, TILE * 2 - 1)] > 0
    return on[hit]


def main(site, *found):
    a = np.concatenate([np.load(f)['cars'] for f in found]).astype(float); x, y, turn, _, *rgb = a.T; rgb = np.stack(rgb, 1); luck = np.random.default_rng(11); n = len(a); stay = np.ones(n, bool)
    c = np.floor(np.stack([x, y]) / TILE).astype(int); parts = []
    for i, j in np.unique(c, axis=1).T: on = np.flatnonzero((c[0] == i) & (c[1] == j)); parts.append((int(i), int(j), on, x[on], y[on], turn[on]))
    with Pool(4, start, (site,)) as pool:
        for hit in pool.imap_unordered(under, parts, 8): stay[hit] = False
    print(int((~stay).sum()), 'in buildings', flush=True); works = json.load(open(site + '/works.json'))['kinds']; boxes = []
    for name in ('stack', 'bus', 'carts', 'tank', 'fuel'):
        k = works[name]; m = k['n']; X, Y = (np.cumsum(np.frombuffer(base64.b64decode(k[f]), '<i4').astype(float)) / 10 for f in 'xy'); boxes += list(shapely.points(X, Y))
    near = shapely.STRtree(boxes).query(shapely.points(x, y), 'dwithin', distance=6.5)[0]; print(int(stay[np.unique(near)].sum()), 'beside trailers and buses'); stay[near] = False
    a, x, y, turn, rgb = a[stay], x[stay], y[stay], turn[stay], rgb[stay]; n = len(a); paint = np.array(json.loads(subprocess.run(['node', '--input-type=module', '-e', PAINTS, os.path.abspath(os.path.join(site, '..'))], capture_output=True, text=True, check=True).stdout), float)
    yellow = (rgb[:, 0] > 140) & (rgb[:, 1] > 95) & (rgb[:, 2] < rgb[:, 1] * .62); lot = luck.random(n); bright = rgb.mean(1); kind = np.where(yellow, 13, np.where(lot < .44, 9, np.where(lot < np.where(bright > 175, .86, .97), 10, 11)))
    grey = rgb.mean(1, keepdims=True); hue = rgb - grey; deep = np.abs(hue).max(1, keepdims=True); hue *= np.clip((deep - 11) / 13, 0, 1) * 1.7   # a photo from a plane is paler than the paint, and a faint tint is only its light
    seed = np.zeros(n, int); apart = lambda c: np.concatenate([c.mean(-1, keepdims=True), (c - c.mean(-1, keepdims=True)) * 2.2], -1); paint = apart(paint); want = np.concatenate([grey, hue * 2.2], 1)   # a wrong colour is worse than a wrong shade
    for k in range(9, 14):
        q = np.flatnonzero(kind == k)
        for part in np.array_split(q, len(q) // 20000 + 1): d = np.linalg.norm(paint[k - 9][None] - want[part][:, None], axis=2) * .75 + luck.random((len(part), 256)) * 14; seed[part] = d.argmin(1)
    turn = turn + np.pi * (luck.random(n) < .5); i, j = np.floor(x / SIDE).astype(int), np.floor(y / SIDE).astype(int); two = lambda v, w: np.clip((v / SIDE - w) * 65536, 0, 65535).astype(int); X, Y = two(x, i), two(y, j); T = np.round(turn / (2 * math.pi) * 256).astype(int) % 256
    index = json.load(open(site + '/index.json')); new = collections.defaultdict(list); files = {}
    for q in np.lexsort((Y, X >> 11, kind)): new[f'{i[q]}_{j[q]}'].append((kind[q], seed[q], X[q] & 255, X[q] >> 8, Y[q] & 255, Y[q] >> 8, T[q], 2))
    for k in sorted(set(index['o'])):
        p, q = map(int, k.split('_')); f = f'{p // 3}_{q // 3}'
        if f not in files: files[f] = json.load(open(f'{site}/o/{f}.json'))
        if k not in files[f]: continue
        old = np.frombuffer(zlib.decompress(base64.b64decode(files[f][k]), -15), np.uint8).reshape(8, -1).T; keep = old[old[:, 7] != 2]
        if len(keep) == len(old) and k not in new: continue
        both = np.concatenate([keep, np.array(new.pop(k, []), np.uint8).reshape(-1, 8)]); z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); files[f][k] = base64.b64encode(z.compress(both.T.tobytes()) + z.flush()).decode()
    for f, v in files.items(): json.dump(v, open(f'{site}/o/{f}.json', 'w'), separators=(',', ':'))
    print(n - sum(map(len, new.values())), 'cars in parking lots,', sum(map(len, new.values())), 'in squares without streets')


if __name__ == '__main__': main(*sys.argv[1:])
