"""Packs roads, sidewalks, painted lines and curbs for the close-up view.

usage: python3 tools/streets/pack.py WORK site/data EXTRA_JSON      (needs numpy and shapely; run read.py and lines.py first)

site/data/g/{i/3}_{j/3}.json holds, for every square of 2000 m, the base64 of a gzip of: three lengths (4 bytes each), then
1. the ground, in 16 tiles of 500 m, row by row: number of surfaces, and for each its kind (0 road, 1 sidewalk, 2 plaza), the way it runs (180 degrees = 256),
   its number of rings and for each ring the number of corners and the corners, each as steps from the last one in units of 5 cm (all whole numbers take one byte for every 7 bits, sign last);
2. the paint: columns of kind, x, y, angle, length, width, start of the dashes (see `paint` below);
3. stretches of curb, for parked cars and lamps: columns of x, y, angle, length, flags, ends.
EXTRA_JSON gets the signals and mailboxes for tools/things/pack.py.
"""
import base64
import collections
import gzip
import json
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

CELL, TILE, UNIT = 2000, 500, 20   # metres; steps to a metre


def number(out, v):
    v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def turn(g):
    """Which way a surface runs, by its longest edges, as if only right angles existed."""
    c = [np.diff(shapely.get_coordinates(r), axis=0) for r in shapely.get_rings(g)]; d = np.concatenate(c); n = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]) * 4; return (np.arctan2((n * n * np.sin(a)).sum(), (n * n * np.cos(a)).sum()) / 4) % np.pi


def clean(g, least): return [p for p in shapely.get_parts(shapely.make_valid(g)) if p.geom_type == 'Polygon' and p.area > least] if not g.is_empty else []


def cell(job):
    i, j = job; box = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL); wide = box.buffer(30, join_style='mitre')
    def near(t): k = t[1].query(wide); return shapely.union_all(shapely.intersection(shapely.buffer(t[0][k], .01), wide), grid_size=.01) if len(k) else shapely.Polygon()
    r, s, m, p = near(road), near(side), near(median), near(plaza); r = shapely.difference(shapely.difference(r, m), p, grid_size=.01)
    r = shapely.simplify(shapely.buffer(shapely.buffer(r, .15, join_style='mitre'), -.15, join_style='mitre'), .1); slim = shapely.difference(m, shapely.buffer(shapely.buffer(m, -1.6), 1.7)); s = shapely.union_all([s, slim]); s = shapely.simplify(shapely.difference(shapely.difference(s, r), p, grid_size=.01), .16)
    p = shapely.simplify(p, .15); out = bytearray(); X, Y = i * CELL, j * CELL; blocks = []
    for kind, g in ((1, s), (2, p)):   # a whole block's sidewalk runs one way
        for q in clean(g, 1.5): blocks.append((kind, q, turn(q)))
    tree = shapely.STRtree([b[1] for b in blocks]) if blocks else None
    for b in range(4):
        for a in range(4):
            x, y = X + a * TILE, Y + b * TILE; t = shapely.box(x, y, x + TILE, y + TILE); parts = []
            for q in clean(shapely.intersection(r, t), .5): parts.append((0, q, turn(q)))
            if tree is not None:
                for k in tree.query(t):
                    for q in clean(shapely.intersection(blocks[k][1], t), .5): parts.append((blocks[k][0], q, blocks[k][2]))
            number(out, len(parts))
            for kind, q, way in parts:
                number(out, kind); number(out, int(way / np.pi * 256) & 255); rings = []
                for ring in shapely.get_rings(q):
                    c = np.round((shapely.get_coordinates(ring)[:-1] - (x, y)) * UNIT).astype(int); c = c[np.any(c != np.roll(c, 1, 0), 1)]
                    if len(c) > 2: rings.append(c)
                number(out, len(rings))
                for c in rings:
                    number(out, len(c)); u = v = 0
                    for e, f in c.tolist(): number(out, e - u); number(out, f - v); u, v = e, f
    marks, runs, _ = lines.get((i, j), ([], [], [])); at = lambda v, o: np.clip(np.round((np.array(v) - o) / CELL * 65536), 0, 65535).astype('<u2'); angle = lambda v: (np.round(np.array(v) / (2 * np.pi) * 65536).astype(int) & 65535).astype('<u2'); split = lambda v: v.view(np.uint8).reshape(-1, 2).T.tobytes()
    marks = sorted(marks, key=lambda m: (m[0], int(m[2] // 250), m[1])); runs = sorted(runs, key=lambda m: (int(m[1] // 250), m[0])); paint = curb = b''
    if marks: k, mx, my, a, l, w, ph = zip(*marks); paint = bytes(k) + b''.join(split(v) for v in (at(mx, X), at(my, Y), angle(a), np.clip(np.round(np.array(l) * 100), 0, 65535).astype('<u2'))) + bytes(np.clip(np.round(np.array(w) * 20), 1, 255).astype(np.uint8)) + bytes((np.array(ph) / 12 * 256).astype(int).astype(np.uint8))
    if runs: rx, ry, a, l, f, e = zip(*runs); curb = b''.join(split(v) for v in (at(rx, X), at(ry, Y), angle(a), np.clip(np.round(np.array(l) * 100), 0, 65535).astype('<u2'))) + bytes(f) + bytes(e)
    head = np.array([len(out), len(paint), len(curb)], '<u4').tobytes(); return i, j, base64.b64encode(gzip.compress(head + bytes(out) + paint + curb, 9, mtime=0)).decode(), len(out), len(paint), len(curb)


def setup(work):
    global road, side, median, plaza, lines
    tree = lambda n: (lambda g: (g, shapely.STRtree(g)))(shapely.from_wkb(pickle.load(open(f'{work}/{n}.pkl', 'rb'))[0])); road, side, median, plaza = map(tree, ('road', 'side', 'median', 'plaza')); lines = pickle.load(open(f'{work}/lines.pkl', 'rb'))


if __name__ == '__main__':
    work, site, extra = sys.argv[1:4]; only = [tuple(map(int, a.split('_'))) for a in sys.argv[4:]]; lines = pickle.load(open(f'{work}/lines.pkl', 'rb')); files = collections.defaultdict(dict); size = np.zeros(3, int)
    with ProcessPoolExecutor(4, initializer=setup, initargs=(work,)) as pool:
        for i, j, text, *n in pool.map(cell, only or sorted(lines)): files[f'{i // 3}_{j // 3}'][f'{i}_{j}'] = text; size += n
    os.makedirs(f'{site}/g', exist_ok=True); total = 0
    for k, v in files.items(): t = json.dumps(v, separators=(',', ':')); total += len(t); open(f'{site}/g/{k}.json', 'w').write(t)
    index = json.load(open(f'{site}/index.json')); index['g'] = sorted(set(index.get('g', []) if only else []) | {k for v in files.values() for k in v}); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':'))
    if not only:
        M = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]; box = shapely.get_coordinates(shapely.transform(shapely.from_wkb([r['geometry'] for r in pickle.load(open(f'{work}/infra2.pkl', 'rb')) if r['class'] == 'post_box']), M))
        json.dump([[k, round(x, 2), round(y, 2), round(a, 3), 0] for v in lines.values() for k, x, y, a in v[2]] + [[8, round(x, 2), round(y, 2), 0, 0] for x, y in box.tolist()], open(extra, 'w'))
    print(len(files), 'files,', total // 1024, 'KB;', dict(zip(('ground', 'paint', 'curbs'), (size // 1024).tolist())), 'KB before packing')
